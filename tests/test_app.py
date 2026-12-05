import io
import time
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend import audio, models, store
from backend.app import app, timestamp


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path)
    with TestClient(app) as client:
        yield client


def tone_wav(seconds=1, rate=16000):
    out = io.BytesIO()
    rng = np.arange(round(rate * seconds))
    signal = (.3 * np.sin(2 * np.pi * 440 * rng / rate) * 32767).astype("<i2")
    with wave.open(out, "wb") as wav:
        wav.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        wav.writeframes(signal.tobytes())
    return out.getvalue()


def upload(client):
    response = client.post("/api/v1/audio", files={"file": ("tone.wav", tone_wav(), "audio/wav")})
    assert response.status_code == 201, response.text
    return response.json()


def complete(client, response):
    assert response.status_code == 202, response.text
    job = response.json()
    for _ in range(100):
        job = client.get(f"/api/v1/jobs/{job['id']}").json()
        if job["status"] not in {"queued", "running"}:
            break
        time.sleep(.03)
    assert job["status"] == "succeeded", job
    return job


def test_dsp_and_timestamps():
    rate = 16000
    signal = np.sin(2 * np.pi * 440 * np.arange(rate) / rate)
    bins = np.fft.rfftfreq(rate, 1 / rate)
    assert bins[np.argmax(np.abs(np.fft.rfft(signal)))] == 440
    assert audio.waveform(signal) and audio.energy_vad(signal) == [{"start": 0, "end": 1}]
    assert audio.energy_vad(np.zeros(rate)) == []
    assert timestamp(3661.234, ",") == "01:01:01,234"


def test_media_pipeline(client):
    item = upload(client)
    key = item["id"]
    assert item["metadata"]["duration"] == 1
    assert len(item["metadata"]["waveform"]) == 240
    response = client.get(f"/api/v1/audio/{key}/play", headers={"Range": "bytes=0-43"})
    assert response.status_code == 206
    assert response.content[:4] == b"RIFF"
    for operation in ("normalize", "resample", "mono", "trim", "highpass", "denoise", "vad"):
        job = complete(client, client.post("/api/v1/process", json={"audio_id": key, "operation": operation}))
        assert job["result"]
    assert client.get(f"/api/v1/audio/{key}").json()["metadata"]["sha256"] == item["metadata"]["sha256"]
    assert client.delete(f"/api/v1/audio/{key}").status_code == 204
    assert client.get("/api/v1/audio").json() == []
    assert client.get("/api/v1/jobs").json() == []


def test_video_audio_extraction(client, tmp_path):
    source = tmp_path / "test.mp4"
    audio.run("ffmpeg", ["-f", "lavfi", "-i", "color=s=64x64:r=10", "-f", "lavfi",
                         "-i", "sine=frequency=440", "-t", "1", "-c:a", "aac", str(source)])
    response = client.post("/api/v1/audio", files={"file": ("test.mp4", source.read_bytes(), "video/mp4")})
    assert response.status_code == 201, response.text
    assert response.json()["metadata"]["codec"] == "aac"


def test_transcript_lifecycle(client, monkeypatch):
    monkeypatch.setattr(models, "registry", lambda: [{"available": True}, {"available": True}])
    monkeypatch.setattr(models, "transcribe", lambda *_: {"language": "hi", "segments": [
        {"start": 0.05, "end": .8, "original": "नमस्ते", "text": "नमस्ते"}]})
    item = upload(client)
    job = complete(client, client.post("/api/v1/process", json={"audio_id": item["id"],
                                                                "operation": "transcribe", "language": "hi"}))
    path = "/api/v1/transcripts/" + job["id"]
    response = client.patch(path, json={"segments": ["नमस्ते दुनिया"]})
    assert response.json()["segments"][0]["original"] == "नमस्ते"
    for kind in ["txt", "json", "srt", "vtt"]:
        response = client.get(path + "/export", params={"format": kind})
        assert response.status_code == 200
        assert "नमस्ते दुनिया" in response.text


def test_tts_lifecycle(client, monkeypatch):
    monkeypatch.setattr(models, "registry", lambda: [{"available": True}, {"available": True}])

    def render(_text, _speed, path):
        path.write_bytes(tone_wav())
        return {"duration": 1, "sample_rate": 16000}

    monkeypatch.setattr(models, "synthesize", render)
    job = complete(client, client.post("/api/v1/tts", json={"text": "Hello"}))
    response = client.get(f"/api/v1/jobs/{job['id']}/speech?download=true")
    assert response.content.startswith(b"RIFF")
    assert "attachment" in response.headers["content-disposition"]


def test_reject_invalid_media_and_inputs(client):
    invalid = client.post("/api/v1/audio", files={"file": ("sound.wav", b"no", "audio/wav")})
    assert invalid.status_code == 422
    assert client.post("/api/v1/tts", json={"text": "a", "voice": "../../etc/passwd"}).status_code == 422
    assert client.post("/api/v1/tts", json={"text": "   "}).status_code == 422
    assert client.post("/api/v1/tts", json={"text": "a"}, headers={"Origin": "https://example.com"}).status_code == 403
    assert client.get("/api/v1/audio/../../etc/passwd").status_code == 404


def test_size_limit_and_generated_storage_keys(client, monkeypatch):
    import backend.app as app_module

    monkeypatch.setattr(app_module, "MAX_BYTES", 32)
    assert client.post("/api/v1/audio", files={"file": ("tone.wav", tone_wav(), "audio/wav")}).status_code == 413
    assert not list(store.ROOT.glob("*.source"))
    monkeypatch.setattr(app_module, "MAX_BYTES", 1024**2)
    response = client.post("/api/v1/audio", files={"file": ("../tone.wav", tone_wav(), "text/plain")})
    assert response.status_code == 201
    assert response.json()["title"] == "tone.wav"
    assert (store.ROOT / (response.json()["id"] + ".source")).is_file()
