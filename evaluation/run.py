"""Repeatable CPU evaluation for human speech and separate generated probes."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import resource
import statistics
import unicodedata

import jiwer
import numpy as np

from backend import audio, models


def normalized(text):
    text = unicodedata.normalize("NFC", text).casefold()
    return " ".join("".join(" " if unicodedata.category(c).startswith("P") else c
                            for c in text).split())


def summarize(rows):
    references = [normalized(item["reference"]) for item in rows]
    hypotheses = [normalized(item["hypothesis"]) for item in rows]
    return {"count": len(rows), "wer": jiwer.wer(references, hypotheses),
            "cer": jiwer.cer(references, hypotheses),
            "mean_inference_ms": round(statistics.mean(item["inference_ms"] for item in rows)),
            "median_rtf": round(statistics.median(item["rtf"] for item in rows), 4),
            "p95_ms": round(float(np.percentile([item["inference_ms"] for item in rows], 95))),
            "language_accuracy": statistics.mean(item["detected_language"] == item["language"] for item in rows)}


def evaluate(manifest):
    results = defaultdict(list)
    for item in manifest:
        path = Path(item["path"])
        signal = audio.samples(path)
        for mode, language, beam in (("auto", None, 1), ("forced", item["language"], 1),
                                     ("forced_beam5", item["language"], 5)):
            result = models.transcribe(signal, language, beam, True)
            row = {key: item[key] for key in ("id", "language", "reference")}
            row.update(hypothesis=" ".join(segment["text"] for segment in result["segments"]),
                       detected_language=result["language"], inference_ms=result["inference_ms"],
                       setup_ms=result["setup_ms"], rtf=result["rtf"])
            results[f"{item['language']}/{mode}"].append(row)
    return {key: {"summary": summarize(rows), "cases": rows} for key, rows in results.items()}


def generated_probes(output, human_case):
    piper = []
    for i, text in enumerate(("A short sentence.", "The release is on April 15, 2026.",
                              "The CPU runs inference at twenty four kilohertz.")):
        for speed in (1, 1.25):
            result = models.synthesize(text, speed, output / f"probe-{i}-{speed}.wav")
            piper.append(dict(result, speed=speed, text=text))
    source = audio.samples(Path(human_case["path"]))
    filtered = {}
    noise = np.random.default_rng(7).normal(0, .01, len(source))
    noisy = np.clip(source + noise, -1, 1).astype(np.float32)
    path = output / "noisy.wav"
    audio.write_wav(path, noisy)
    for operation in ("baseline", "normalize", "trim", "denoise"):
        candidate = output / f"processed-{operation}.wav"
        shift = 0
        if operation != "baseline":
            shift = audio.preprocess(path, candidate, operation, 16000, 1)
        signal = audio.samples(candidate) if operation != "baseline" else noisy
        result = models.transcribe(signal, human_case["language"], 1, True)
        hypothesis = " ".join(segment["text"] for segment in result["segments"])
        filtered[operation] = {"transcript": hypothesis, "offset": shift, "rtf": result["rtf"],
                               "wer": jiwer.wer(normalized(human_case["reference"]), normalized(hypothesis))}
    padded = np.pad(source, (8000, 16000))
    windows = np.arange(len(padded)) / 16000
    reference = (windows >= .5) & (windows < .5 + len(source) / 16000)
    def score(regions):
        hypothesis = np.zeros(len(padded), dtype=bool)
        for start, end in regions:
            hypothesis[round(start * 16000):round(end * 16000)] = True
        true = np.count_nonzero(reference & hypothesis)
        precision = true / max(1, np.count_nonzero(hypothesis))
        recall = true / np.count_nonzero(reference)
        return {"precision": precision, "recall": recall, "f1": 2 * precision * recall / max(1e-9, precision + recall)}
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    energy = audio.energy_vad(padded)
    neural = get_speech_timestamps(padded, VadOptions())
    return {"tts": piper, "preprocessing_one_noisy_clip": filtered,
            "vad_proxy": {"energy": score([(s["start"], s["end"]) for s in energy]),
                          "silero": score([(s["start"] / 16000, s["end"] / 16000) for s in neural])}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("data/eval/manifest.json"))
    parser.add_argument("--output", type=Path, default=Path("data/eval/report.json"))
    args = parser.parse_args()
    inputs = json.loads(args.manifest.read_text())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = {"asr": evaluate(inputs), "probes": generated_probes(args.output.parent, inputs[0]),
              "peak_rss_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)}
    hindi = next((item for item in inputs if item["language"] == "hi"), None)
    if hindi:
        source = audio.samples(Path(hindi["path"]))
        translated = models.transcribe(source, "hi", 5, True, task="translate")
        report["translation_demo"] = {
            "case_id": hindi["id"], "source_reference": hindi["reference"],
            "english_output": " ".join(segment["text"] for segment in translated["segments"]),
            "inference_ms": translated["inference_ms"],
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    for key, result in report["asr"].items():
        print(key, result["summary"])
    print("Peak RSS MiB", report["peak_rss_mib"])
