"""Provision the two approved CPU checkpoints in the project model directory."""
import hashlib
import json
from pathlib import Path

from huggingface_hub import HfApi, hf_hub_download, snapshot_download

ROOT = Path("models")
WHISPER = "Systran/faster-whisper-base"
PIPER = "rhasspy/piper-voices"
VOICE = "en_GB-alba-medium"
VOICE_DIR = "en/en_GB/alba/medium"
WEIGHT_HASHES = {
    "whisper-base/model.bin": "d01c3014881c9c6f3133c182f3d2887eb6ca1c789a7538c5c007196857a0a6a9",
    f"{VOICE}.onnx": "1f9da809b6da1ef4190bb5dd6cce4f4af803274539e9cf9e0693085150bac3d7",
}

if __name__ == "__main__":
    api = HfApi()
    revisions = {repo: api.model_info(repo, revision=revision).sha
                 for repo, revision in ((WHISPER, "ebe41f7"), (PIPER, "0ca208a"))}
    snapshot_download(WHISPER, revision=revisions[WHISPER], local_dir=ROOT / "whisper-base",
                      allow_patterns=["*.json", "model.bin", "*.txt", "README.md"])
    for name in (f"{VOICE}.onnx", f"{VOICE}.onnx.json", "MODEL_CARD"):
        downloaded = Path(hf_hub_download(PIPER, f"{VOICE_DIR}/{name}",
                                          revision=revisions[PIPER], local_dir=ROOT / "piper"))
        destination = ROOT / (name if name != "MODEL_CARD" else "ALBA_MODEL_CARD")
        downloaded.replace(destination)
    for relative, expected in WEIGHT_HASHES.items():
        with (ROOT / relative).open("rb") as checkpoint:
            actual = hashlib.file_digest(checkpoint, "sha256").hexdigest()
        if actual != expected:
            (ROOT / relative).unlink()
            raise ValueError(f"Checksum mismatch for {relative}")
    (ROOT / "revisions.json").write_text(json.dumps(revisions, indent=2) + "\n")
