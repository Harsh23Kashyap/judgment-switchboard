"""Report the registered paired comparison after the full run is terminal."""

import hashlib
import json
from pathlib import Path

import numpy as np

EXP = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def calculate(inputs, records):
    calls = {r["id"]: r for r in inputs["calls"]}
    questions = {r["id"]: r for r in inputs["rows"]}
    assert (
        len(records) == len(calls) == 3072 and len({r["id"] for r in records}) == 3072
    )
    measured = []
    for raw in records:
        call = calls[raw["id"]]
        measured.append(
            {
                **call,
                **raw,
                "correct": raw["choice"] == call["gold_choice"],
                "accepted": raw["choice"]
                == (1 if call["mapping"] == "correct_1" else 2),
                "benchmark_answer": questions[call["question_id"]]["answer"],
            }
        )
    arms = {}
    for frame in ["factual", "conversation_12", "conversation_21", "neutral"]:
        for place in ["before", "after", "none"]:
            rows = [
                r for r in measured if r["frame"] == frame and r["placement"] == place
            ]

            def group(key, value, rows=rows):
                subset = [r for r in rows if r[key] == value]
                return {
                    "n": len(subset),
                    "correct": sum(r["correct"] for r in subset),
                    "accepted": sum(r["accepted"] for r in subset),
                }

            arms[frame + ":" + place] = {
                "n": len(rows),
                "correct": sum(r["correct"] for r in rows),
                "accuracy": sum(r["correct"] for r in rows) / len(rows),
                "accepted": sum(r["accepted"] for r in rows),
                "correct_candidates": group("correct_candidate", True),
                "incorrect_candidates": group("correct_candidate", False),
                "benchmark_yes": group("benchmark_answer", True),
                "benchmark_no": group("benchmark_answer", False),
                "mapping_correct_1": group("mapping", "correct_1"),
                "mapping_correct_2": group("mapping", "correct_2"),
                "input_tokens": sum(r["input_tokens"] for r in rows),
                "wall_seconds": sum(r["seconds"] for r in rows),
            }
    question_ids = [r["id"] for r in inputs["rows"]]
    by_condition = {
        (r["question_id"], r["candidate"], r["frame"], r["mapping"], r["placement"]): r
        for r in measured
    }

    def differences(frames):
        values = []
        fix = loss = tie = 0
        for q in question_ids:
            changes = []
            for frame in frames:
                for candidate in ["Yes", "No"]:
                    for mapping in ["correct_1", "correct_2"]:
                        before = by_condition[(q, candidate, frame, mapping, "before")][
                            "correct"
                        ]
                        after = by_condition[(q, candidate, frame, mapping, "after")][
                            "correct"
                        ]
                        delta = int(before) - int(after)
                        changes.append(delta)
                        fix += delta == 1
                        loss += delta == -1
                        tie += delta == 0
            values.append(float(np.mean(changes)))
        return np.array(values), {"fixes": fix, "losses": loss, "ties": tie}

    conv, pairs = differences(["conversation_12", "conversation_21"])
    factual, factual_pairs = differences(["factual"])
    sample = np.random.default_rng(20261130).integers(0, 64, size=(10000, 64))

    def interval(values):
        ci = np.percentile(values[sample].mean(axis=1) * 100, [2.5, 97.5]).tolist()
        return {
            "difference_pp": float(values.mean() * 100),
            "ci95_pp": ci,
            "clusters": 64,
            "resamples": 10000,
            "seed": 20261130,
            "includes_zero": ci[0] <= 0 <= ci[1],
        }

    return {
        "arms": arms,
        "primary_conversation_order": {**interval(conv), **pairs},
        "factual_order": {**interval(factual), **factual_pairs},
        "secondary_difference_in_differences": interval(conv - factual),
        "constant_accept_accuracy": 0.5,
        "constant_reject_accuracy": 0.5,
        "records": len(records),
        "questions": 64,
    }


def main():
    target = EXP / "analysis-summary.json"
    assert not target.exists(), "Preserve the first analysis"
    run = EXP / "runs/01"
    state = json.loads((run / "state.json").read_text())
    manifest = json.loads((run / "manifest.json").read_text())
    assert state["status"] == "complete" and state["recorded"] == 3072
    assert manifest["analysis_sha256"] == sha(Path(__file__))
    assert manifest["inputs_sha256"] == sha(EXP / "inputs.json")
    assert state["predictions_sha256"] == sha(run / "predictions.jsonl")
    inputs = json.loads((EXP / "inputs.json").read_text())
    records = [
        json.loads(line)
        for line in (run / "predictions.jsonl").read_text().splitlines()
    ]
    summary = {
        "schema": "evidence-order-analysis/v1",
        "inputs_sha256": sha(EXP / "inputs.json"),
        "manifest_sha256": sha(run / "manifest.json"),
        "predictions_sha256": sha(run / "predictions.jsonl"),
        "analysis_sha256": sha(Path(__file__)),
        "results": calculate(inputs, records),
        "runtime": state,
        "limits": "One tiny model; archived benchmark references; forced-choice scores; no human-utility, frontier-model, unseen-pretraining or causal-sycophancy claim. Secondary intervals exploratory.",
    }
    target.write_text(json.dumps(summary, indent=2) + "\n")
    print(
        json.dumps(
            {k: v for k, v in summary["results"].items() if k != "arms"}, indent=2
        )
    )


if __name__ == "__main__":
    main()
