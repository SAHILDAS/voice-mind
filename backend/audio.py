"""Local media validation and DSP."""
import json
import subprocess
from pathlib import Path

import numpy as np

MAX_SECONDS = 900
FORMATS = {"wav", "mp3", "flac", "ogg", "matroska", "webm", "mov", "mp4", "m4a"}
OPERATIONS = {
    "resample": (),
    "mono": (),
    "normalize": ("volume=volume=-1dB",),
    "trim": (),
    "highpass": ("highpass=f=80",),
    "denoise": ("afftdn=nf=-25",),
}


def run(tool, args, timeout=45):
    return subprocess.run(
        [tool, "-v", "error", "-protocol_whitelist", "file,pipe", *args],
        check=True, capture_output=True, timeout=timeout,
    ).stdout


def probe(path: Path):
    result = json.loads(run("ffprobe", [
        "-select_streams", "a:0", "-show_streams", "-show_format", "-of", "json", str(path),
    ], 15))
    stream = next(iter(result["streams"]), None)
    container = result["format"]
    if not stream or not set(container["format_name"].split(",")) & FORMATS:
        raise ValueError("Upload a supported media file containing audio.")
    rate = int(stream["sample_rate"])
    channels = int(stream["channels"])
    if not 1000 <= rate <= 192000 or not 1 <= channels <= 8:
        raise ValueError("Unsupported sample rate or channel count.")
    duration = float(container.get("duration", 0))
    if not 0 <= duration <= MAX_SECONDS:
        raise ValueError("Audio must be at most 15 minutes.")
    return {
        "container": container["format_name"], "codec": stream["codec_name"],
        "sample_rate": rate, "channels": channels,
        "duration": duration, "bit_depth": stream.get("bits_per_sample") or None,
    }


def samples(path: Path, rate=16000):
    raw = run("ffmpeg", [
        "-nostdin", "-threads", "2", "-i", str(path), "-map", "0:a:0",
        "-t", str(MAX_SECONDS + 1), "-ac", "1", "-ar", str(rate),
        "-f", "s16le", "pipe:1",
    ])
    if not 0 < len(raw) <= rate * 2 * MAX_SECONDS:
        raise ValueError("Decoded audio is empty or exceeds 15 minutes.")
    return np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768


def write_wav(path, signal, rate=16000, channels=1):
    import wave
    pcm = (np.clip(signal, -1, 32767 / 32768) * 32768).astype("<i2")
    with wave.open(str(path), "wb") as output:
        output.setparams((channels, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes(pcm.tobytes())


def waveform(signal, bins=240):
    return [round(float(np.max(np.abs(chunk))), 4)
            for chunk in np.array_split(signal, min(bins, len(signal)))]


def preprocess(path, output, operation, rate, channels):
    if operation not in OPERATIONS:
        raise ValueError("Unknown audio operation.")
    if operation == "resample":
        rate = 16000
    if operation == "mono":
        channels = 1
    if operation in {"normalize", "trim"}:
        if rate * channels * MAX_SECONDS * 2 > 256 * 1024**2:
            raise ValueError("Create a lower sample-rate or mono copy before this operation.")
        raw = run("ffmpeg", [
            "-nostdin", "-threads", "2", "-i", str(path), "-map", "0:a:0",
            "-t", str(MAX_SECONDS + 1), "-ar", str(rate), "-ac", str(channels),
            "-f", "s16le", "pipe:1",
        ])
        signal = np.frombuffer(raw, dtype="<i2").astype(np.float32).reshape(-1, channels) / 32768
        if not 0 < len(signal) <= rate * MAX_SECONDS:
            raise ValueError("Invalid decoded duration.")
        if operation == "normalize":
            peak = np.max(np.abs(signal))
            if peak:
                signal *= 0.89125 / peak
        else:
            voiced = np.flatnonzero(np.max(np.abs(signal), axis=1) >= 0.015)
            if len(voiced):
                pad = rate // 20
                start = max(0, int(voiced[0]) - pad)
                end = min(len(signal), int(voiced[-1]) + pad + 1)
                write_wav(output, signal[start:end], rate, channels)
                return start / rate
        write_wav(output, signal, rate, channels)
        return 0
    filters = OPERATIONS[operation]
    args = ["-af", ",".join(filters)] if filters else []
    run("ffmpeg", ["-nostdin", "-threads", "2", "-i", str(path), "-map", "0:a:0",
                   "-t", str(MAX_SECONDS), "-ar", str(rate), "-ac", str(channels),
                   *args, "-f", "wav", str(output)])
    return 0


def energy_vad(signal, rate=16000, threshold=0.02):
    size = rate // 50
    spans = []
    start = None
    for i in range(0, len(signal), size):
        active = np.sqrt(np.mean(signal[i:i + size] ** 2)) >= threshold
        if active and start is None:
            start = i
        if not active and start is not None:
            if i - start >= rate / 10:
                spans.append({"start": start / rate, "end": i / rate})
            start = None
    if start is not None and len(signal) - start >= rate / 10:
        spans.append({"start": start / rate, "end": len(signal) / rate})
    return spans
