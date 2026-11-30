"""Repeat the frozen validator in a disposable copy without overwriting receipts."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]


def main():
    seal = json.loads((EXP / "baseline-seal.json").read_text())
    with tempfile.TemporaryDirectory(prefix="evidence-order-check-") as temporary:
        root = Path(temporary)
        for name in seal["files"]:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, target)
        target = root / "experiments/evidence-order-v2"
        shutil.copytree(
            EXP, target, ignore=shutil.ignore_patterns("__pycache__", "*.tmp")
        )
        source = root / "sources/released/data"
        source.symlink_to(ROOT / "sources/released/data", target_is_directory=True)
        expected = json.loads((target / "independent-validation.json").read_text())
        (target / "independent-validation.json").unlink()
        subprocess.run(
            [sys.executable, str(target / "validate_results.py")], check=True
        )
        actual = json.loads((target / "independent-validation.json").read_text())
        assert actual == expected, "Repeated validation receipt differs"
    print(
        "PASS: frozen validation repeated in disposable copy; first receipt untouched"
    )


if __name__ == "__main__":
    main()
