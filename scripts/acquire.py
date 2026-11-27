"""Fetch the pinned public result files without API credentials."""

import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
REVISION = "296bd82f17b0d8d68dfeeacefa60523ac62b6d1b"
FILES = [
    f"data/results/results_{m}.csv"
    for m in ["gpt", "mistral", "gemma", "llama8b", "llama3b"]
] + ["LICENSE"]


def main():
    existing = ROOT / "sources/manifest.json"
    expected = (
        {r["path"]: r["sha256"] for r in json.loads(existing.read_text())["files"]}
        if existing.exists()
        else {}
    )
    manifest = []
    for name in FILES:
        target = ROOT / "sources/released" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and str(target.relative_to(ROOT)) in expected:
            raw = target.read_bytes()
        else:
            raw = urlopen(
                f"https://raw.githubusercontent.com/LadyPary/llm-conversational-judgment/{REVISION}/{name}",
                timeout=60,
            ).read()
        digest = hashlib.sha256(raw).hexdigest()
        if (
            str(target.relative_to(ROOT)) in expected
            and expected[str(target.relative_to(ROOT))] != digest
        ):
            raise ValueError(f"Pinned source hash mismatch: {name}")
        target.write_bytes(raw)
        manifest.append(
            {
                "path": str(target.relative_to(ROOT)),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "bytes": len(raw),
            }
        )
    (ROOT / "sources/manifest.json").write_text(
        json.dumps({"revision": REVISION, "files": manifest}, indent=2) + "\n"
    )
    print(f"Saved {len(manifest)} pinned source files")


if __name__ == "__main__":
    main()
