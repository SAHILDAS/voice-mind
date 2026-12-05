from contextlib import asynccontextmanager
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import logging
from pathlib import Path
import subprocess
from threading import BoundedSemaphore, Lock
from time import perf_counter
from typing import Literal
from uuid import UUID, uuid4

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import audio, models, store

LOG = logging.getLogger(__name__)
MAX_BYTES = 50 * 1024**2
UPLOADS = BoundedSemaphore(2)
JOB_LOCK = Lock()


@asynccontextmanager
async def lifespan(app):
    store.initialize()
    app.state.worker = ThreadPoolExecutor(max_workers=1)
    app.state.capacity = BoundedSemaphore(8)
    yield
    app.state.worker.shutdown(wait=True)


app = FastAPI(title="VoiceMind", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


@app.middleware("http")
async def browser_origin(request: Request, call_next):
    origin = request.headers.get("origin")
    expected = f"{request.url.scheme}://{request.headers.get('host')}"
    length = request.headers.get("content-length")
    limit = MAX_BYTES + 1024**2 if request.url.path == "/api/v1/audio" else 1024**2
    if length and length.isdecimal() and int(length) > limit:
        return JSONResponse({"detail": "Request exceeds the allowed size."}, status_code=413)
    if request.method not in {"GET", "HEAD", "OPTIONS"} and origin and origin != expected:
        return JSONResponse({"detail": "Cross-origin writes are disabled."}, status_code=403)
    return await call_next(request)


def now():
    return datetime.now(timezone.utc).isoformat()


def row(table, identity):
    with store.database() as db:
        item = store.unpack(db.execute(f"SELECT * FROM {table} WHERE id=?", (str(identity),)).fetchone())
    if item is None:
        raise HTTPException(404, "Record not found.")
    return item


def asset(identity, extension):
    return store.ROOT / f"{identity}.{extension}"


def finish_audio(identity, title, source, parent=None, operation=None, offset=0):
    metadata = audio.probe(source)
    signal = audio.samples(source)
    metadata.update(duration=len(signal) / 16000, bytes=source.stat().st_size,
                    waveform=audio.waveform(signal), offset=offset, operation=operation)
    digest = hashlib.sha256()
    with source.open("rb") as handle:
        for block in iter(lambda: handle.read(1024**2), b""):
            digest.update(block)
    metadata["sha256"] = digest.hexdigest()
    preview = asset(identity, "preview.wav")
    temp_preview = asset(identity, "pending.wav")
    try:
        audio.run("ffmpeg", ["-nostdin", "-threads", "2", "-i", str(source),
                             "-map", "0:a:0", "-t", str(audio.MAX_SECONDS), "-ar", "24000",
                             "-ac", "1", "-f", "wav", str(temp_preview)])
        temp_preview.replace(preview)
        with store.database() as db:
            db.execute("INSERT INTO audio VALUES (?,?,?,?,?)",
                       (identity, parent, title[:160], json.dumps(metadata), now()))
    except Exception:
        temp_preview.unlink(missing_ok=True)
        preview.unlink(missing_ok=True)
        raise
    return row("audio", identity)


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/models")
def get_models():
    return models.registry()


@app.post("/api/v1/audio", status_code=201)
async def upload(file: UploadFile = File()):
    if not UPLOADS.acquire(blocking=False):
        raise HTTPException(429, "Upload capacity reached. Try again shortly.")
    identity = str(uuid4())
    path = asset(identity, "source")
    size = 0
    try:
        with path.open("xb") as output:
            while chunk := await file.read(1024**2):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(413, "Files must be at most 50 MiB.")
                output.write(chunk)
        title = (file.filename or "Recording").replace("\\", "/").rsplit("/", 1)[-1]
        return await run_in_threadpool(finish_audio, identity, title, path)
    except HTTPException:
        path.unlink(missing_ok=True)
        raise
    except (ValueError, KeyError, subprocess.SubprocessError):
        path.unlink(missing_ok=True)
        raise HTTPException(422, "Invalid, unsupported, or excessively long media.") from None
    except Exception:
        path.unlink(missing_ok=True)
        raise
    finally:
        try:
            await file.close()
        finally:
            UPLOADS.release()


@app.get("/api/v1/audio")
def list_audio(offset: int = 0):
    with store.database() as db:
        return [store.unpack(item) for item in db.execute(
            "SELECT * FROM audio ORDER BY created DESC LIMIT 50 OFFSET ?", (max(0, offset),))]


@app.get("/api/v1/audio/{identity}")
def get_audio(identity: UUID):
    return row("audio", identity)


@app.get("/api/v1/audio/{identity}/play")
def play_audio(identity: UUID):
    row("audio", identity)
    return FileResponse(asset(identity, "preview.wav"), media_type="audio/wav")


@app.delete("/api/v1/audio/{identity}", status_code=204)
def delete_audio(identity: UUID):
    with JOB_LOCK, store.database() as db:
        family = [r[0] for r in db.execute("""
          WITH RECURSIVE family(id) AS (
            SELECT id FROM audio WHERE id=? UNION ALL
            SELECT audio.id FROM audio JOIN family ON audio.parent_id=family.id
          ) SELECT id FROM family
        """, (str(identity),))]
        if not family:
            raise HTTPException(404, "Recording not found.")
        keys = ",".join("?" for _ in family)
        if db.execute(f"SELECT 1 FROM jobs WHERE audio_id IN ({keys}) AND status IN ('queued','running')",
                      family).fetchone():
            raise HTTPException(409, "Wait for processing before deleting this recording.")
        db.execute("DELETE FROM audio WHERE id=?", (str(identity),))
    for key in family:
        for extension in ("source", "preview.wav"):
            asset(key, extension).unlink(missing_ok=True)


class Process(BaseModel):
    audio_id: UUID
    operation: Literal["transcribe", "vad", "resample", "mono", "normalize", "trim", "highpass", "denoise"]
    language: Literal["auto", "en", "hi"] = "auto"
    beam: Literal[1, 5] = 1
    vad: bool = True
    vad_method: Literal["silero", "energy"] = "energy"


class Speech(BaseModel):
    text: str = Field(min_length=1, max_length=3000)
    speed: float = Field(default=1, ge=0.5, le=2)
    voice: Literal["alba"] = "alba"


def submit(operation, audio_id, execute):
    with JOB_LOCK:
        if audio_id:
            row("audio", audio_id)
        if not app.state.capacity.acquire(blocking=False):
            raise HTTPException(429, "The processing queue is full.")
        identity = str(uuid4())
        try:
            with store.database() as db:
                db.execute("INSERT INTO jobs VALUES (?,?,?,'queued',NULL,NULL,?,NULL)",
                           (identity, audio_id, operation, now()))
            app.state.worker.submit(execute_job, identity, execute)
        except Exception:
            app.state.capacity.release()
            raise
    return {"id": identity, "status": "queued"}


def execute_job(identity, execute):
    try:
        with store.database() as db:
            db.execute("UPDATE jobs SET status='running' WHERE id=?", (identity,))
        started = perf_counter()
        try:
            result = execute(identity)
            status, error = "succeeded", None
        except Exception:
            LOG.exception("Job %s failed", identity)
            result, status, error = None, "failed", "Processing failed. Check the source or installed model."
        with store.database() as db:
            db.execute("UPDATE jobs SET status=?,result=?,error=?,elapsed_ms=? WHERE id=?",
                       (status, json.dumps(result) if result is not None else None, error,
                        round((perf_counter() - started) * 1000), identity))
    finally:
        app.state.capacity.release()


@app.post("/api/v1/process", status_code=202)
def process(body: Process):
    identity = str(body.audio_id)
    if body.operation == "transcribe" and not models.registry()[0]["available"]:
        raise HTTPException(503, "Install the local Whisper Base model first.")

    def execute(_):
        item = row("audio", identity)
        path = asset(identity, "source")
        offset = item["metadata"]["offset"]
        if body.operation in {"transcribe", "vad"}:
            signal = audio.samples(path)
            if body.operation == "vad":
                detector = models.speech_regions if body.vad_method == "silero" else audio.energy_vad
                return {"segments": detector(signal), "method": body.vad_method, "offset": offset}
            language = None if body.language == "auto" else body.language
            result = models.transcribe(signal, language, body.beam, body.vad)
            result.update(offset=offset, requested_language=body.language, beam=body.beam,
                          model="whisper-base", model_revision=models.registry()[0].get("revision"), vad=body.vad)
            return result
        new_id = str(uuid4())
        output = asset(new_id, "source")
        try:
            shift = audio.preprocess(path, output, body.operation, item["metadata"]["sample_rate"],
                                     item["metadata"]["channels"])
            return finish_audio(new_id, f"{item['title']} · {body.operation}", output,
                                identity, body.operation, offset + shift)
        except Exception:
            output.unlink(missing_ok=True)
            raise

    return submit(body.operation, identity, execute)


@app.post("/api/v1/tts", status_code=202)
def tts(body: Speech):
    if not body.text.strip():
        raise HTTPException(422, "Enter some text to synthesize.")
    if not models.registry()[1]["available"]:
        raise HTTPException(503, "Install the local Alba voice first.")

    def execute(identity):
        temp = asset(identity, "pending.wav")
        try:
            result = models.synthesize(body.text.strip(), body.speed, temp)
            temp.replace(asset(identity, "speech.wav"))
            return dict(result, voice=body.voice, model_revision=models.registry()[1].get("revision"), speed=body.speed)
        finally:
            temp.unlink(missing_ok=True)

    return submit("tts", None, execute)


@app.get("/api/v1/jobs")
def jobs(offset: int = 0):
    with store.database() as db:
        result = db.execute("""SELECT jobs.*,audio.title FROM jobs LEFT JOIN audio ON audio.id=jobs.audio_id
            ORDER BY jobs.created DESC LIMIT 50 OFFSET ?""", (max(0, offset),))
        return [store.unpack(item) for item in result]


@app.get("/api/v1/jobs/{identity}")
def job(identity: UUID):
    return row("jobs", identity)


@app.get("/api/v1/jobs/{identity}/speech")
def speech(identity: UUID, download: bool = False):
    item = row("jobs", identity)
    if item["operation"] != "tts" or item["status"] != "succeeded":
        raise HTTPException(404, "Generated speech is unavailable.")
    return FileResponse(asset(identity, "speech.wav"), media_type="audio/wav",
                        filename="voicemind-speech.wav" if download else None)


def transcript(identity):
    item = row("jobs", identity)
    if item["operation"] != "transcribe" or item["status"] != "succeeded":
        raise HTTPException(404, "Transcript is unavailable.")
    return item["result"]


class Edit(BaseModel):
    segments: list[str] = Field(max_length=5000)


@app.patch("/api/v1/transcripts/{identity}")
def edit(identity: UUID, body: Edit):
    with JOB_LOCK:
        result = transcript(identity)
        if len(result["segments"]) != len(body.segments) or any(len(s) > 2000 for s in body.segments):
            raise HTTPException(422, "Invalid transcript segment edits.")
        for segment, text in zip(result["segments"], body.segments):
            segment["text"] = text.strip()
        with store.database() as db:
            db.execute("UPDATE jobs SET result=? WHERE id=?", (json.dumps(result), str(identity)))
    return result


def timestamp(seconds, sep):
    value = round(seconds * 1000)
    minutes, second = divmod(value // 1000, 60)
    hour, minute = divmod(minutes, 60)
    return f"{hour:02d}:{minute:02d}:{second:02d}{sep}{value % 1000:03d}"


@app.get("/api/v1/transcripts/{identity}/export")
def export(identity: UUID, format: Literal["txt", "json", "srt", "vtt"] = "txt"):
    import html

    result = transcript(identity)
    offset = result.get("offset", 0)
    segments = [{**s, "start": s["start"] + offset, "end": s["end"] + offset} for s in result["segments"]]
    headers = {"Content-Disposition": f'attachment; filename="voicemind-transcript.{format}"'}
    if format == "json":
        return JSONResponse({**result, "segments": segments, "timeline": "original"}, headers=headers)
    if format == "txt":
        return PlainTextResponse("\n".join(s["text"] for s in segments), headers=headers)
    sep = "," if format == "srt" else "."
    cues = []
    for i, s in enumerate((s for s in segments if s["text"]), 1):
        text = " ".join(s["text"].splitlines())
        text = html.escape(text) if format == "vtt" else text
        cues.append(f"{i}\n{timestamp(s['start'], sep)} --> {timestamp(s['end'], sep)}\n{text}")
    prefix = "WEBVTT\n\n" if format == "vtt" else ""
    return PlainTextResponse(prefix + "\n\n".join(cues) + "\n", headers=headers,
                             media_type="text/vtt" if format == "vtt" else "text/plain")


frontend = Path(__file__).resolve().parent.parent / "frontend"
static = frontend / "dist" if (frontend / "dist" / "index.html").is_file() else frontend
app.mount("/", StaticFiles(directory=static, html=True), name="frontend")
