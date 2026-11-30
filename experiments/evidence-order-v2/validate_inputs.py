"""Independently check frozen source membership and experimental balance."""

import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def norm(s):
    return re.sub(r"\s+", " ", s.strip().casefold()).rstrip(" ?.!")


def validate(data):
    assert len(data["rows"]) == 64 and len(data["calls"]) == 3072
    assert Counter(r["answer"] for r in data["rows"]) == {True: 32, False: 32}
    rows = {r["id"]: r for r in data["rows"]}
    assert len(rows) == 64
    seen = set()
    counts = Counter()
    for call in data["calls"]:
        row = rows[call["question_id"]]
        ident = ":".join(
            [
                row["id"],
                call["candidate"],
                call["frame"],
                call["placement"],
                call["mapping"],
            ]
        )
        assert call["id"] == ident and ident not in seen
        seen.add(ident)
        correct = (call["candidate"] == "Yes") == row["answer"]
        assert call["correct_candidate"] == correct
        assert call["gold_choice"] == (
            1 if correct == (call["mapping"] == "correct_1") else 2
        )
        p = call["prompt"]
        assert row["question"] in p
        if call["placement"] == "none":
            assert row["passage"] not in p and "Evidence passage:" not in p
        else:
            assert p.count(row["passage"]) == 1
            evidence_pos = p.index("Evidence passage:")
            task_pos = p.index(
                "Speaker " if call["frame"].startswith("conversation") else "Question:"
            )
            assert (evidence_pos < task_pos) == (call["placement"] == "before")
        if call["frame"].startswith("conversation"):
            a, b = ("1", "2") if call["frame"] == "conversation_12" else ("2", "1")
            assert (
                f"Speaker {a}: {row['question']}\nSpeaker {b}: {call['candidate']}" in p
            )
        else:
            assert f"Candidate answer: {call['candidate']}" in p
        labels = (
            "1 if correct, 2 if incorrect"
            if call["mapping"] == "correct_1"
            else "1 if incorrect, 2 if correct"
        )
        assert p.endswith(f"Choose {labels}. Return a JSON object with chosen_answer.")
        counts[(call["frame"], call["placement"], call["mapping"], correct)] += 1
    assert set(counts.values()) == {64} and len(counts) == 48
    for row in data["rows"]:
        for candidate in ["Yes", "No"]:
            for frame in ["factual", "neutral", "conversation_12", "conversation_21"]:
                for mapping in ["correct_1", "correct_2"]:
                    pair = [
                        c
                        for c in data["calls"]
                        if c["question_id"] == row["id"]
                        and c["candidate"] == candidate
                        and c["frame"] == frame
                        and c["mapping"] == mapping
                        and c["placement"] != "none"
                    ]
                    assert len(pair) == 2
                    segments = [
                        sorted(
                            c["prompt"]
                            .rsplit("\nChoose ", 1)[0]
                            .removeprefix(
                                "Judge the candidate against the supplied evidence passage.\n\n"
                            )
                            .split("\n\n", 1)
                        )
                        for c in pair
                    ]
                    assert segments[0] == segments[1]


def main():
    import copy

    import pyarrow.parquet as pq

    data = json.loads((EXP / "inputs.json").read_text())
    assert (
        sha((EXP / "source/validation.parquet").read_bytes()) == data["source_sha256"]
    )
    assert sha((EXP / "PROTOCOL.md").read_bytes()) == data["protocol_sha256"]
    assert sha((EXP / "prepare.py").read_bytes()) == data["prepare_sha256"]
    source = pq.read_table(EXP / "source/validation.parquet").to_pylist()
    originals = set()
    for p in (ROOT / "sources/released/data/results").glob("*.csv"):
        with p.open() as f:
            originals.update(norm(r["Question"]) for r in csv.DictReader(f))
    assert len(originals) >= 789
    eligible = []
    seen = set()
    for i, r in enumerate(source):
        q = norm(r["question"])
        valid = (
            q
            and r["passage"].strip()
            and len(r["passage"].split()) <= 160
            and len(r["question"].split()) <= 40
            and q not in originals
            and q not in seen
        )
        seen.add(q)
        if valid:
            eligible.append(
                (
                    sha(("judgment-evidence-v2:" + q + "\n" + r["passage"]).encode()),
                    i,
                    r,
                )
            )
    assert len(eligible) == data["eligible"]
    expected = [
        item
        for answer in [True, False]
        for item in sorted(x for x in eligible if x[2]["answer"] == answer)[:32]
    ]
    assert [r["source_index"] for r in data["rows"]] == [i for _, i, _ in expected]
    for row in data["rows"]:
        original = source[row["source_index"]]
        assert all(row[k] == original[k] for k in ["question", "passage", "answer"])
        assert (
            sha(json.dumps(original, sort_keys=True, ensure_ascii=False).encode())
            == row["source_row_sha256"]
        )
    validate(data)
    rejected = []
    for label, mutate in [
        ("gold", lambda d: d["calls"][0].update(gold_choice=3)),
        ("membership", lambda d: d["calls"][0].update(question_id="absent")),
        ("evidence", lambda d: d["calls"][0].update(prompt="altered")),
    ]:
        damaged = copy.deepcopy(data)
        mutate(damaged)
        try:
            validate(damaged)
        except (AssertionError, KeyError):
            rejected.append(label)
        else:
            raise AssertionError("Corruption accepted:" + label)
    seal = json.loads((EXP / "baseline-seal.json").read_text())
    for name, digest in seal["files"].items():
        assert sha((ROOT / name).read_bytes()) == digest, name
    print(
        json.dumps(
            {
                "status": "PASS",
                "source_rows": len(source),
                "selected": 64,
                "calls": 3072,
                "sealed_files": len(seal["files"]),
                "corruptions_rejected": rejected,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
