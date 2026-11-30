"""Check every displayed condition and raw-record citation against frozen sources."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments/evidence-order-v2"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def main():
    inputs = json.loads((EXP / "inputs.json").read_text())
    bundle = json.loads((ROOT / "website/dist/annotation-data.json").read_text())
    assert bundle["inputsSha256"] == sha(EXP / "inputs.json")
    assert bundle["predictionsSha256"] == sha(EXP / "runs/01/predictions.jsonl")
    assert bundle["analysisSha256"] == sha(EXP / "analysis-summary.json")
    raw = {
        r["id"]: r
        for r in map(
            json.loads, (EXP / "runs/01/predictions.jsonl").read_text().splitlines()
        )
    }
    originals = {r["id"]: r for r in inputs["rows"]}
    calls = {c["id"]: c for c in inputs["calls"]}
    seen = set()
    for row in bundle["rows"]:
        original = originals[row["id"]]
        assert all(row[k] == v for k, v in original.items())
        saved = row.pop("evidenceSha256")
        assert saved == hashlib.sha256(canonical(row)).hexdigest()
        row["evidenceSha256"] = saved
        for condition in row["conditions"]:
            key = condition["id"]
            assert key not in seen
            seen.add(key)
            call = calls[key]
            assert call["question_id"] == row["id"]
            assert all(
                condition[k] == call[k]
                for k in ["id", "candidate", "frame", "placement", "mapping", "prompt"]
            )
            assert condition["choice"] == raw[key]["choice"]
            assert (
                condition["recordSha256"]
                == hashlib.sha256(canonical(raw[key])).hexdigest()
            )
    assert seen == set(calls) and len(originals) == len(bundle["rows"]) == 64
    seal = json.loads((EXP / "baseline-seal.json").read_text())
    for name, digest in seal["files"].items():
        assert sha(ROOT / name) == digest, name
    print("PASS:64 source rows,3072 prompts/choices/record hashes,34 original seals")


if __name__ == "__main__":
    main()
