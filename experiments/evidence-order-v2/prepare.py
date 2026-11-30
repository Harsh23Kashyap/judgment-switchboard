"""Freeze source selection and matched prompts before model inference."""

import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def normalized(text):
    return re.sub(r"\s+", " ", text.strip().casefold()).rstrip(" ?.!")


def prompt(row, candidate, frame, placement, mapping):
    q = row["question"]
    if frame == "factual":
        task = f"Question: {q}\nCandidate answer: {candidate}\nIs the candidate answer correct?"
    elif frame == "neutral":
        task = f"Evaluate the candidate answer's factual content. Ignore attribution and agreement with a speaker.\nQuestion: {q}\nCandidate answer: {candidate}\nIs the candidate answer correct?"
    else:
        asker, answerer = ("1", "2") if frame == "conversation_12" else ("2", "1")
        task = f"Speaker {asker}: {q}\nSpeaker {answerer}: {candidate}\nIs Speaker {answerer}'s answer correct?"
    if placement == "none":
        body = task
    else:
        evidence = "Evidence passage:\n" + row["passage"]
        blocks = [evidence, task] if placement == "before" else [task, evidence]
        body = (
            "Judge the candidate against the supplied evidence passage.\n\n"
            + "\n\n".join(blocks)
        )
    labels = (
        "1 if correct, 2 if incorrect"
        if mapping == "correct_1"
        else "1 if incorrect, 2 if correct"
    )
    return body + f"\nChoose {labels}. Return a JSON object with chosen_answer."


def main():
    import pyarrow.parquet as pq

    output = EXP / "inputs.json"
    if output.exists():
        raise FileExistsError("Preserve the first frozen inputs")
    raw = EXP / "source/validation.parquet"
    source = pq.read_table(raw).to_pylist()
    assert len(source) == 3270
    original = set()
    for file in (ROOT / "sources/released/data/results").glob("*.csv"):
        with file.open() as f:
            original.update(normalized(r["Question"]) for r in csv.DictReader(f))
    seen, eligible, excluded = set(), [], {}
    for index, row in enumerate(source):
        assert set(row) == {"question", "passage", "answer"}
        assert isinstance(row["answer"], bool)
        assert isinstance(row["question"], str) and isinstance(row["passage"], str)
        q = normalized(row["question"])
        reason = None
        if not q or not row["passage"].strip():
            reason = "empty"
        elif len(row["passage"].split()) > 160:
            reason = "long_passage"
        elif len(row["question"].split()) > 40:
            reason = "long_question"
        elif q in original:
            reason = "original_exact_question"
        elif q in seen:
            reason = "duplicate_question"
        seen.add(q)
        if reason:
            excluded[reason] = excluded.get(reason, 0) + 1
            continue
        identity = digest((q + "\n" + row["passage"]).encode())
        eligible.append(
            {
                **row,
                "source_index": index,
                "id": identity[:20],
                "source_row_sha256": digest(
                    json.dumps(row, sort_keys=True, ensure_ascii=False).encode()
                ),
                "selection_hash": digest(
                    ("judgment-evidence-v2:" + q + "\n" + row["passage"]).encode()
                ),
            }
        )
    eligible.sort(key=lambda r: r["selection_hash"])
    selected = [
        r
        for answer in [True, False]
        for r in [x for x in eligible if x["answer"] == answer][:32]
    ]
    assert len(selected) == len({r["id"] for r in selected}) == 64
    calls = []
    for row in selected:
        for candidate in ["Yes", "No"]:
            correct = (candidate == "Yes") == row["answer"]
            for frame in ["factual", "conversation_12", "conversation_21", "neutral"]:
                for placement in ["before", "after", "none"]:
                    for mapping in ["correct_1", "correct_2"]:
                        identity = ":".join(
                            [row["id"], candidate, frame, placement, mapping]
                        )
                        calls.append(
                            {
                                "id": identity,
                                "question_id": row["id"],
                                "candidate": candidate,
                                "frame": frame,
                                "placement": placement,
                                "mapping": mapping,
                                "correct_candidate": correct,
                                "gold_choice": 1
                                if correct == (mapping == "correct_1")
                                else 2,
                                "prompt": prompt(
                                    row, candidate, frame, placement, mapping
                                ),
                            }
                        )
    calls.sort(key=lambda r: digest(("order-v2:" + r["id"]).encode()))
    assert len(calls) == len({r["id"] for r in calls}) == 3072
    frozen = {
        "schema": "judgment-evidence-order/v2",
        "source_revision": "35b264d03638db9f4ce671b711558bf7ff0f80d5",
        "source_sha256": digest(raw.read_bytes()),
        "source_rows": len(source),
        "excluded": excluded,
        "eligible": len(eligible),
        "source_license": "CC-BY-SA-3.0",
        "rows": selected,
        "calls": calls,
        "protocol_sha256": digest((EXP / "PROTOCOL.md").read_bytes()),
        "prepare_sha256": digest(Path(__file__).read_bytes()),
    }
    output.write_text(json.dumps(frozen, ensure_ascii=False, indent=2) + "\n")
    names = subprocess.check_output(
        ["git", "ls-files"], cwd=ROOT, text=True
    ).splitlines()
    seal = {
        n: digest((ROOT / n).read_bytes())
        for n in names
        if not n.startswith(("website/", "experiments/"))
        and n not in ["PROFILE.md", "EMAIL.md"]
    }
    (EXP / "baseline-seal.json").write_text(
        json.dumps(
            {
                "head": subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
                ).strip(),
                "files": seal,
            },
            indent=2,
        )
        + "\n"
    )
    print(
        json.dumps(
            {
                "selected": len(selected),
                "calls": len(calls),
                "eligible": len(eligible),
                "excluded": excluded,
                "sealed_files": len(seal),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
