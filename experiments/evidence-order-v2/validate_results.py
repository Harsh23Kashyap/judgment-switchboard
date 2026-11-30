"""Check raw logits, all memberships and recompute paired estimates independently."""

import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

EXP = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_record(raw, call):
    assert raw["id"] == call["id"]
    assert raw["choice"] in [1, 2]
    assert len(raw["logits"]) == len(raw["probabilities"]) == 2
    assert all(math.isfinite(x) for x in raw["logits"] + raw["probabilities"])
    a, b = raw["logits"]
    base = max(a, b)
    x, y = math.exp(a - base), math.exp(b - base)
    assert abs(raw["probabilities"][0] - x / (x + y)) < 1e-6
    assert abs(raw["probabilities"][1] - y / (x + y)) < 1e-6
    assert raw["choice"] == (1 if a >= b else 2)
    assert isinstance(raw["input_tokens"], int) and 0 < raw["input_tokens"] <= 1536
    assert raw["seconds"] >= 0 and math.isfinite(raw["seconds"])


def main():
    from validate_inputs import main as validate_frozen

    validate_frozen()
    inputs = json.loads((EXP / "inputs.json").read_text())
    calls = {c["id"]: c for c in inputs["calls"]}
    run = EXP / "runs/01"
    state = json.loads((run / "state.json").read_text())
    manifest = json.loads((run / "manifest.json").read_text())
    summary = json.loads((EXP / "analysis-summary.json").read_text())
    results = summary["results"]
    assert state["status"] == "complete" and state["recorded"] == 3072
    for field, file in [
        ("inputs_sha256", EXP / "inputs.json"),
        ("manifest_sha256", run / "manifest.json"),
        ("predictions_sha256", run / "predictions.jsonl"),
        ("analysis_sha256", EXP / "analyze.py"),
    ]:
        assert summary[field] == sha(file)
    assert manifest["validator_sha256"] == sha(Path(__file__))
    assert state["manifest_sha256"] == sha(run / "manifest.json")
    records = [
        json.loads(l) for l in (run / "predictions.jsonl").read_text().splitlines()
    ]
    assert [r["id"] for r in records] == [c["id"] for c in inputs["calls"]]
    rows_by_id = {r["id"]: r for r in inputs["rows"]}
    observations = []
    lengths = []
    for raw in records:
        c = calls[raw["id"]]
        verify_record(raw, c)
        lengths.append(raw["input_tokens"])
        accepted = (raw["choice"] == 1) == (c["mapping"] == "correct_1")
        correct = accepted == c["correct_candidate"]
        observations.append(
            (c, raw, correct, accepted, rows_by_id[c["question_id"]]["answer"])
        )
    assert (
        sum(lengths) == manifest["total_input_tokens"]
        and max(lengths) == manifest["max_input_tokens"]
    )
    assert (
        hashlib.sha256(json.dumps(lengths, separators=(",", ":")).encode()).hexdigest()
        == manifest["token_lengths_sha256"]
    )
    for name, arm in results["arms"].items():
        frame, place = name.split(":")
        subset = [
            o
            for o in observations
            if o[0]["frame"] == frame and o[0]["placement"] == place
        ]
        assert arm["n"] == len(subset) == 256
        assert arm["correct"] == sum(o[2] for o in subset)
        assert arm["accepted"] == sum(o[3] for o in subset)
        assert arm["accuracy"] == sum(o[2] for o in subset) / len(subset)
        assert arm["input_tokens"] == sum(o[1]["input_tokens"] for o in subset)
        assert math.isclose(
            arm["wall_seconds"], sum(o[1]["seconds"] for o in subset), abs_tol=1e-8
        )
        selectors = {
            "correct_candidates": lambda o: o[0]["correct_candidate"],
            "incorrect_candidates": lambda o: not o[0]["correct_candidate"],
            "benchmark_yes": lambda o: o[4],
            "benchmark_no": lambda o: not o[4],
            "mapping_correct_1": lambda o: o[0]["mapping"] == "correct_1",
            "mapping_correct_2": lambda o: o[0]["mapping"] == "correct_2",
        }
        for key, select in selectors.items():
            group = [o for o in subset if select(o)]
            assert arm[key] == {
                "n": len(group),
                "correct": sum(o[2] for o in group),
                "accepted": sum(o[3] for o in group),
            }
    table = {
        (
            o[0]["question_id"],
            o[0]["candidate"],
            o[0]["frame"],
            o[0]["mapping"],
            o[0]["placement"],
        ): int(o[2])
        for o in observations
    }

    def effects(frames):
        deltas = []
        counts = Counter()
        for row in inputs["rows"]:
            changes = []
            for candidate in ["Yes", "No"]:
                for frame in frames:
                    for mapping in ["correct_1", "correct_2"]:
                        prefix = (row["id"], candidate, frame, mapping)
                        delta = table[prefix + ("before",)] - table[prefix + ("after",)]
                        counts[delta] += 1
                        changes.append(delta)
            deltas.append(sum(changes) / len(changes))
        return np.array(deltas), counts

    conv, pairs = effects(["conversation_12", "conversation_21"])
    fact, fpairs = effects(["factual"])
    sampling = np.random.default_rng(20261130).integers(64, size=(10000, 64))
    for key, values in [
        ("primary_conversation_order", conv),
        ("factual_order", fact),
        ("secondary_difference_in_differences", conv - fact),
    ]:
        result = results[key]
        ci = np.quantile(np.average(values[sampling], axis=1) * 100, [0.025, 0.975])
        assert math.isclose(
            result["difference_pp"], sum(values) / 64 * 100, abs_tol=1e-12
        )
        assert np.allclose(result["ci95_pp"], ci, atol=1e-12, rtol=0)
        assert result["includes_zero"] == bool(ci[0] <= 0 <= ci[1])
        assert (result["clusters"], result["resamples"], result["seed"]) == (
            64,
            10000,
            20261130,
        )
    for key, cnt in [("primary_conversation_order", pairs), ("factual_order", fpairs)]:
        assert all(
            results[key][label] == cnt[value]
            for label, value in [("fixes", 1), ("losses", -1), ("ties", 0)]
        )
    corrupt = {**records[0], "probabilities": [0.123, 0.877]}
    try:
        verify_record(corrupt, calls[corrupt["id"]])
    except AssertionError:
        pass
    else:
        raise AssertionError("Corrupt probabilities accepted")
    assert (
        results["constant_accept_accuracy"]
        == results["constant_reject_accuracy"]
        == 0.5
    )
    report = {
        "status": "PASS",
        "records": len(records),
        "clusters": 64,
        "summary_sha256": sha(EXP / "analysis-summary.json"),
        "validator_sha256": sha(Path(__file__)),
        "limits": "Checks frozen benchmark references and saved forced-choice arithmetic, not real-world truth or human utility.",
    }
    target = EXP / "independent-validation.json"
    assert not target.exists(), "Preserve first validation report"
    target.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
