"""Provider adapters for explicitly provisioned, offline models."""
import json
import os
import time
import wave
from pathlib import Path
from threading import Lock

ROOT = Path(os.environ.get("VOICEMIND_MODELS", "models")).resolve()
ASR = ROOT / "whisper-base"
VOICE = ROOT / "en_GB-alba-medium.onnx"
LOCK = Lock()
_asr = None
_voice = None


def registry():
    revisions_path = ROOT / "revisions.json"
    try:
        revisions = json.loads(revisions_path.read_text()) if revisions_path.is_file() else {}
    except (OSError, ValueError):
        revisions = {}
    return [
        {"id": "whisper-base", "name": "Faster Whisper Base", "task": "ASR",
         "available": all((ASR / f).is_file() for f in ("model.bin", "config.json", "tokenizer.json")),
         "loaded": _asr is not None, "languages": ["en", "hi"],
         "revision": revisions.get("Systran/faster-whisper-base")},
        {"id": "alba", "name": "Piper · Alba", "task": "TTS",
         "available": VOICE.is_file() and VOICE.with_suffix(".onnx.json").is_file(),
         "loaded": _voice is not None, "languages": ["en"],
         "revision": revisions.get("rhasspy/piper-voices")},
    ]


def transcribe(signal, language, beam, vad, task="transcribe"):
    global _asr
    with LOCK:
        start = time.perf_counter()
        if _asr is None:
            from faster_whisper import WhisperModel
            _asr = WhisperModel(str(ASR), device="cpu", compute_type="int8",
                                cpu_threads=4, local_files_only=True)
        loaded = time.perf_counter()
        segments, info = _asr.transcribe(signal, language=language, beam_size=beam,
                                         vad_filter=vad, condition_on_previous_text=False, task=task)
        rows = [{"start": round(s.start, 3), "end": round(s.end, 3),
                 "original": s.text.strip(), "text": s.text.strip()}
                for s in segments if s.text.strip() and s.end > s.start]
        elapsed = time.perf_counter() - loaded
        return {"segments": rows, "language": info.language,
                "language_probability": info.language_probability,
                "inference_ms": round(elapsed * 1000),
                "setup_ms": round((loaded - start) * 1000),
                "rtf": round(elapsed / (len(signal) / 16000), 4)}


def speech_regions(signal):
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    with LOCK:
        return [{"start": span["start"] / 16000, "end": span["end"] / 16000}
                for span in get_speech_timestamps(signal, VadOptions())]


def synthesize(text, speed, path):
    global _voice
    with LOCK:
        start = time.perf_counter()
        from piper import PiperVoice, SynthesisConfig
        if _voice is None:
            _voice = PiperVoice.load(VOICE, use_cuda=False)
        loaded = time.perf_counter()
        with wave.open(str(path), "wb") as output:
            _voice.synthesize_wav(text, output, syn_config=SynthesisConfig(length_scale=1 / speed))
        elapsed = time.perf_counter() - loaded
        with wave.open(str(path), "rb") as result:
            sample_rate = result.getframerate()
            duration = result.getnframes() / sample_rate
        if duration <= 0:
            raise ValueError("The voice returned empty speech.")
        return {"duration": duration, "sample_rate": sample_rate,
                "inference_ms": round(elapsed * 1000),
                "setup_ms": round((loaded - start) * 1000),
                "rtf": round(elapsed / duration, 4)}
