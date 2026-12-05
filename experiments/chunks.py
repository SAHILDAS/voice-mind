"""Replay a clip in chunks and measure the CPU cost of incremental inference."""
import argparse
import json
from pathlib import Path
import time

from jiwer import wer

from backend import audio, models
from evaluation.run import normalized

RATE = 16000
WINDOW = 4 * RATE
OVERLAP = RATE
HOP = WINDOW - OVERLAP


def replay(signal, language):
    segments = []
    windows = []
    for start in range(0, len(signal), HOP):
        end = min(start + WINDOW, len(signal))
        final = end == len(signal)
        began = time.perf_counter()
        result = models.transcribe(signal[start:end], language, 1, True)
        elapsed = time.perf_counter() - began
        lower = start + OVERLAP / 2 if start else 0
        upper = end if final else end - OVERLAP / 2
        for segment in result["segments"]:
            left = start / RATE + segment["start"]
            right = start / RATE + segment["end"]
            midpoint = (left + right) * RATE / 2
            if lower <= midpoint <= upper:
                segments.append({"start": left, "end": right, "text": segment["text"]})
        windows.append({"audio_available_at_seconds": end / RATE, "decode_seconds": elapsed,
                        "has_partial": bool(result["segments"])})
        if final:
            break
    return segments, windows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("data/eval/manifest.json"))
    args = parser.parse_args()
    case = json.loads(args.manifest.read_text())[1]
    signal = audio.samples(Path(case["path"]))
    batch = models.transcribe(signal, case["language"], 1, True)
    segments, windows = replay(signal, case["language"])
    partial = next((window for window in windows if window["has_partial"]), None)
    batch_text = " ".join(segment["text"] for segment in batch["segments"])
    chunk_text = " ".join(segment["text"] for segment in segments)
    print(json.dumps({
        "clip": case["id"], "duration_seconds": len(signal) / RATE,
        "windows": windows, "estimated_first_partial_seconds": (
            partial["audio_available_at_seconds"] + partial["decode_seconds"] if partial else None),
        "last_decode_seconds": windows[-1]["decode_seconds"],
        "batch_wer": wer(normalized(case["reference"]), normalized(batch_text)),
        "chunk_wer": wer(normalized(case["reference"]), normalized(chunk_text)),
    }, indent=2))
