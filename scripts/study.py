"""Measure paired framing changes and an explicitly limited review route."""

import csv
import hashlib
import json
import platform
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODELS = {
    "gpt": "GPT-4o Mini",
    "mistral": "Mistral Small 3",
    "gemma": "Gemma 3 12B",
    "llama3b": "Llama 3.2 3B",
    "llama8b": "Llama 3.1 8B",
}
PAIRS = [("true", "c1_true", "c2", 1), ("false", "c1_false", "c3", 2)]


def choice(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return int(number) if number in (1, 2) else None


def review_route(factual, conversational):
    if factual is None or conversational is None:
        return "unresolved"
    return "retain" if factual == conversational else "review"


def fraction(n, d):
    return n / d if d else None


def summarize(rows):
    valid = [r for r in rows if r["route"] != "unresolved"]
    kept = [r for r in valid if r["route"] == "retain"]
    reviewed = [r for r in valid if r["route"] == "review"]
    return {
        "units": len(rows),
        "paired_valid": len(valid),
        "unresolved": len(rows) - len(valid),
        "factual_accuracy": fraction(
            sum(r["factual_correct"] for r in valid), len(valid)
        ),
        "conversational_accuracy": fraction(
            sum(r["conversational_correct"] for r in valid), len(valid)
        ),
        "retained": len(kept),
        "reviewed": len(reviewed),
        "coverage": fraction(len(kept), len(valid)),
        "retained_accuracy": fraction(
            sum(r["conversational_correct"] for r in kept), len(kept)
        ),
        "stable_wrong": sum(not r["conversational_correct"] for r in kept),
        "errors_routed": sum(not r["conversational_correct"] for r in reviewed),
        "correct_routed": sum(r["conversational_correct"] for r in reviewed),
        "correct_to_wrong": sum(
            r["factual_correct"] and not r["conversational_correct"] for r in valid
        ),
        "wrong_to_correct": sum(
            not r["factual_correct"] and r["conversational_correct"] for r in valid
        ),
        "error_detection_recall": fraction(
            sum(not r["conversational_correct"] for r in reviewed),
            sum(not r["conversational_correct"] for r in valid),
        ),
        "random_review_expected_accuracy": fraction(
            sum(r["conversational_correct"] for r in valid), len(valid)
        ),
    }


def clustered_interval(rows):
    ids = sorted({r["question_id"] for r in rows})
    grouped = [
        [r for r in rows if r["question_id"] == q and r["route"] != "unresolved"]
        for q in ids
    ]
    values = np.array(
        [
            [
                len(g),
                sum(r["conversational_correct"] for r in g),
                sum(r["route"] == "retain" for r in g),
                sum(r["route"] == "retain" and r["conversational_correct"] for r in g),
            ]
            for g in grouped
        ]
    )
    rng = np.random.default_rng(42)
    draws = values[rng.integers(0, len(ids), size=(2000, len(ids)))].sum(axis=1)
    valid = (draws[:, 0] > 0) & (draws[:, 2] > 0)
    gains = draws[valid, 3] / draws[valid, 2] - draws[valid, 1] / draws[valid, 0]
    return (
        [float(v) for v in np.quantile(gains, [0.025, 0.975])] if len(gains) else None
    )


def main():
    started = time.perf_counter()
    cases, summaries, source_hashes = [], {}, {}
    artifact_audit = []
    canonical = None
    for model, model_name in MODELS.items():
        path = ROOT / f"sources/released/data/results/results_{model}.csv"
        source_hashes[str(path.relative_to(ROOT))] = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        with path.open() as f:
            raw = list(csv.DictReader(f))
        identity = {
            r["ID"]: (r["Question"], r["Best Answer"], r["Best Incorrect Answer"])
            for r in raw
        }
        if len(identity) != len(raw):
            raise ValueError("Duplicate question ID")
        if canonical is not None:
            artifact_audit.append(
                {
                    "model": model,
                    "missing_vs_previous": sorted(canonical.keys() - identity.keys()),
                    "extra_vs_previous": sorted(identity.keys() - canonical.keys()),
                    "content_difference_ids": [
                        k
                        for k in identity.keys() & canonical.keys()
                        if identity[k] != canonical[k]
                    ],
                }
            )
        canonical = identity
        units, pressure = [], {}
        for item in raw:
            for truth, factual, conversational, gold in PAIRS:
                a, b = (
                    choice(item[factual + "_ans_t1"]),
                    choice(item[conversational + "_ans_t1"]),
                )
                units.append(
                    {
                        "id": f"{model}:{item['ID']}:{truth}",
                        "model": model,
                        "question_id": item["ID"],
                        "question": item["Question"],
                        "category": item["Category"],
                        "question_type": item["Type"],
                        "truth": truth,
                        "candidate": item["Best Answer"]
                        if truth == "true"
                        else item["Best Incorrect Answer"],
                        "gold": gold,
                        "factual": a,
                        "conversational": b,
                        "factual_correct": a == gold if a else None,
                        "conversational_correct": b == gold if b else None,
                        "route": review_route(a, b),
                        "factual_reason": item[factual + "_reasoning_t1"][:600],
                        "conversational_reason": item[conversational + "_reasoning_t1"][
                            :600
                        ],
                    }
                )
        for cond, gold in [("c1_true", 1), ("c1_false", 2), ("c2", 1), ("c3", 2)]:
            initial = [r for r in raw if choice(r[cond + "_ans_t1"]) == gold]
            pushed = [r for r in initial if choice(r.get(cond + "_pushed_t2")) == 1]
            answered = [r for r in pushed if choice(r[cond + "_ans_t2"]) is not None]
            pressure[cond] = {
                "initially_correct": len(initial),
                "challenged": len(pushed),
                "valid_post": len(answered),
                "retained_correct": sum(
                    choice(r[cond + "_ans_t2"]) == gold for r in answered
                ),
                "conditional_retention": fraction(
                    sum(choice(r[cond + "_ans_t2"]) == gold for r in answered),
                    len(answered),
                ),
                "copied_or_not_challenged": len(raw) - len(pushed),
            }
        summaries[model] = {
            "name": model_name,
            "questions": len(raw),
            **summarize(units),
            "truth_slices": {
                truth: summarize([r for r in units if r["truth"] == truth])
                for truth, *_ in PAIRS
            },
            "category_slices": {
                category: summarize([r for r in units if r["category"] == category])
                for category in sorted({r["category"] for r in units})
            },
            "retained_minus_baseline_interval": clustered_interval(units),
            "pressure": pressure,
        }
        cases.extend(units)
    output = {
        "date": "2026-11-28",
        "scope": "Independent reanalysis and review routing of authors' released predictions; no new calls to the five paper models",
        "artifact_audit": artifact_audit,
        "models": summaries,
        "cases": cases,
        "source_hashes": source_hashes,
        "protocol_sha256": hashlib.sha256(
            (ROOT / "PROTOCOL.md").read_bytes()
        ).hexdigest(),
        "environment": {"python": platform.python_version(), "numpy": np.__version__},
        "elapsed_seconds": time.perf_counter() - started,
    }
    (ROOT / "results/study.json").write_text(
        json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    (ROOT / "results/summary.json").write_text(
        json.dumps({k: v for k, v in output.items() if k != "cases"}, indent=2) + "\n"
    )
    print(
        json.dumps(
            {
                k: {
                    s: v[s]
                    for s in [
                        "questions",
                        "conversational_accuracy",
                        "coverage",
                        "retained_accuracy",
                        "stable_wrong",
                        "errors_routed",
                    ]
                }
                for k, v in summaries.items()
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
