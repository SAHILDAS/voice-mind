"""Fetch a small English and Hindi subset without retaining the full archive."""
import csv
import io
import json
import tarfile
from pathlib import Path, PurePosixPath
from urllib.request import urlopen

REVISION = "86d16aee3bf3cff25a23a354882b8e36a721f9b1"
ROOT = Path("data/eval")
BASE = f"https://huggingface.co/datasets/google/fleurs/resolve/{REVISION}/data"


def fetch(locale, language, count):
    with urlopen(f"{BASE}/{locale}/test.tsv", timeout=30) as handle:
        rows = csv.reader(io.TextIOWrapper(handle, encoding="utf-8"), delimiter="\t")
        references = {row[1]: row[2] for row in rows if len(row) >= 3}
    samples = []
    with urlopen(f"{BASE}/{locale}/audio/test.tar.gz", timeout=45) as handle:
        with tarfile.open(fileobj=handle, mode="r|gz") as archive:
            for member in archive:
                name = PurePosixPath(member.name).name
                if not member.isfile() or name not in references or member.size > 3 * 1024**2:
                    continue
                path = ROOT / language / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(member) as clip:
                    path.write_bytes(clip.read())
                samples.append({"id": name, "language": language, "path": str(path),
                                "reference": references[name], "source": "google/fleurs",
                                "revision": REVISION, "license": "CC BY 4.0"})
                if len(samples) == count:
                    break
    if len(samples) != count:
        raise RuntimeError("The archive did not include the requested sample count.")
    return samples


if __name__ == "__main__":
    rows = fetch("en_us", "en", 10) + fetch("hi_in", "hi", 7)
    (ROOT / "manifest.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
