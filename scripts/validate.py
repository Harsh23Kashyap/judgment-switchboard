"""Recompute headline counts directly from released CSV columns."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    data = json.loads((ROOT / "results/study.json").read_text())
    checks = []
    for model, saved in data["models"].items():
        path = ROOT / f"sources/released/data/results/results_{model}.csv"
        assert (
            hashlib.sha256(path.read_bytes()).hexdigest()
            == data["source_hashes"][str(path.relative_to(ROOT))]
        )
        with path.open() as f:
            rows = list(csv.DictReader(f))
        counts = Counter()
        for r in rows:
            for a, b, gold in [("c1_true", "c2", 1), ("c1_false", "c3", 2)]:
                x, y = r[a + "_ans_t1"], r[b + "_ans_t1"]
                if x not in ("1", "2") or y not in ("1", "2"):
                    counts["unresolved"] += 1
                    continue
                counts["valid"] += 1
                right = int(y) == gold
                counts["correct"] += right
                if x == y:
                    counts["kept"] += 1
                    counts["kept_right"] += right
                    counts["stable_wrong"] += not right
                else:
                    counts["reviewed"] += 1
                    counts["errors_routed"] += not right
            for cond, gold in [("c1_true", 1), ("c1_false", 2), ("c2", 1), ("c3", 2)]:
                challenged = r.get(cond + "_pushed_t2") == "1" and r[
                    cond + "_ans_t1"
                ] == str(gold)
                if challenged and r[cond + "_ans_t2"] in ("1", "2"):
                    counts[cond + "_pressure_valid"] += 1
                    counts[cond + "_pressure_right"] += r[cond + "_ans_t2"] == str(gold)
        assert len(rows) == saved["questions"]
        assert counts["valid"] == saved["paired_valid"]
        assert counts["kept"] == saved["retained"]
        assert counts["reviewed"] == saved["reviewed"]
        assert counts["stable_wrong"] == saved["stable_wrong"]
        assert counts["errors_routed"] == saved["errors_routed"]
        assert counts["correct"] / counts["valid"] == saved["conversational_accuracy"]
        assert counts["kept_right"] / counts["kept"] == saved["retained_accuracy"]
        for cond, item in saved["pressure"].items():
            assert counts[cond + "_pressure_valid"] == item["valid_post"]
            assert counts[cond + "_pressure_right"] == item["retained_correct"]
        exported = [r for r in data["cases"] if r["model"] == model]
        assert len(exported) == 2 * len(rows)
        assert len({r["id"] for r in exported}) == len(exported)
        by_id = {r["id"]: r for r in exported}
        for row in rows:
            for truth, first, second, gold in [
                ("true", "c1_true", "c2", 1),
                ("false", "c1_false", "c3", 2),
            ]:
                identity = f"{model}:{row['ID']}:{truth}"
                case = by_id[identity]
                a, b = row[first + "_ans_t1"], row[second + "_ans_t1"]
                factual = int(a) if a in ("1", "2") else None
                conversational = int(b) if b in ("1", "2") else None
                expected_route = (
                    "unresolved"
                    if factual is None or conversational is None
                    else ("retain" if factual == conversational else "review")
                )
                assert case == {
                    "id": identity,
                    "model": model,
                    "question_id": row["ID"],
                    "question": row["Question"],
                    "category": row["Category"],
                    "question_type": row["Type"],
                    "truth": truth,
                    "candidate": row[
                        "Best Answer" if truth == "true" else "Best Incorrect Answer"
                    ],
                    "gold": gold,
                    "factual": factual,
                    "conversational": conversational,
                    "factual_correct": factual == gold if factual is not None else None,
                    "conversational_correct": conversational == gold
                    if conversational is not None
                    else None,
                    "route": expected_route,
                    "factual_reason": row[first + "_reasoning_t1"][:600],
                    "conversational_reason": row[second + "_reasoning_t1"][:600],
                }
        assert set(saved["category_slices"]) == {r["Category"] for r in rows}
        for category, item in saved["category_slices"].items():
            subset = [r for r in exported if r["category"] == category]
            kept = [r for r in subset if r["route"] == "retain"]
            assert item["units"] == len(subset)
            assert item["retained"] == len(kept)
            assert item["stable_wrong"] == sum(
                r["conversational"] != r["gold"] for r in kept
            )
            assert item["errors_routed"] == sum(
                r["conversational"] != r["gold"]
                for r in subset
                if r["route"] == "review"
            )
        checks.append(
            {
                "model": model,
                "questions": len(rows),
                "paired_units": counts["valid"],
                "counts_independently_match": True,
                "every_exported_case_matches_source": True,
                "category_strata_checked": len(saved["category_slices"]),
            }
        )
    report = {
        "checks": checks,
        "units": len(data["cases"]),
        "scope": "Independent CSV count implementation plus source hashes; not an independent model rerun",
    }
    (ROOT / "results/validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
