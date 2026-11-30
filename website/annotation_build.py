"""Project validated frozen model records into the passage review desk."""

import hashlib
import html
import json


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def build(root, web, dist):
    exp = root / "experiments/evidence-order-v2"
    inputs = json.loads((exp / "inputs.json").read_text())
    analysis = json.loads((exp / "analysis-summary.json").read_text())
    validation = json.loads((exp / "independent-validation.json").read_text())
    assert validation["status"] == "PASS" and validation["summary_sha256"] == sha(
        exp / "analysis-summary.json"
    )
    assert analysis["inputs_sha256"] == sha(exp / "inputs.json")
    raw_path = exp / "runs/01/predictions.jsonl"
    assert analysis["predictions_sha256"] == sha(raw_path)
    raw = {r["id"]: r for r in map(json.loads, raw_path.read_text().splitlines())}
    rows = []
    for source in inputs["rows"]:
        conditions = []
        for call in inputs["calls"]:
            if call["question_id"] != source["id"]:
                continue
            record = raw[call["id"]]
            conditions.append(
                {
                    **{
                        k: call[k]
                        for k in [
                            "id",
                            "candidate",
                            "frame",
                            "placement",
                            "mapping",
                            "prompt",
                        ]
                    },
                    "choice": record["choice"],
                    "recordSha256": hashlib.sha256(canonical(record)).hexdigest(),
                }
            )
        assert len(conditions) == 48
        row = {**source, "conditions": conditions}
        row["evidenceSha256"] = hashlib.sha256(canonical(row)).hexdigest()
        rows.append(row)
    bundle = {
        "schema": "passage-annotation/v1",
        "inputsSha256": sha(exp / "inputs.json"),
        "predictionsSha256": sha(raw_path),
        "analysisSha256": sha(exp / "analysis-summary.json"),
        "sourceRevision": inputs["source_revision"],
        "rows": rows,
        "license": "BoolQ text/adaptations CC BY-SA 3.0, Clark et al. 2019; code MIT",
    }
    target = dist / "annotation-data.json"
    target.write_bytes(canonical(bundle))
    primary = analysis["results"]["primary_conversation_order"]
    low, high = primary["ci95_pp"]
    table = []
    for name, arm in analysis["results"]["arms"].items():
        frame, place = name.split(":")
        label = {
            "factual": "Factual",
            "conversation_12": "Speaker1 asks /2 answers",
            "conversation_21": "Speaker2 asks /1 answers",
            "neutral": "Claim-first neutral",
        }[frame]
        table.append(
            f'<tr><th scope="row">{html.escape(label)}</th><td>{place}</td><td>{arm["correct"]}/{arm["n"]}</td><td>{100 * arm["accuracy"]:.2f}%</td><td>{arm["accepted"]}/{arm["n"]}</td><td>{arm["mapping_correct_1"]["correct"]}/128 · {arm["mapping_correct_2"]["correct"]}/128</td></tr>'
        )
    result = f"""<section class="wrap section" id="order-study" tabindex="-1" aria-labelledby="order-heading"><p class="eyebrow">New source-separated follow-up</p><h2 id="order-heading">Evidence first.<br>No clear benefit.</h2><p>All 3,072 planned forced-choice judgments completed on 64 BoolQ questions with pinned Qwen2.5-0.5B-Instruct. The primary conversational before−after effect is <strong>{primary["difference_pp"]:+.2f} percentage points</strong>,95% question-cluster interval {low:+.2f} to {high:+.2f}. It includes zero. Evidence first fixes {primary["fixes"]} decisions and makes {primary["losses"]} others wrong, with {primary["ties"]} ties across 512 matched pairs.</p><p>A post-run diagnostic finds all 512 conversational evidence-first choices select token 1, including when 1 means incorrect. Reversing the response mapping exposes that collapse; pooled acceptance alone hides it. No prompts were tuned or rerun.</p><div class="table-wrap" role="region" aria-label="New evidence-order results" tabindex="0"><table><caption>256 choices per cell: 64 questions × 2 candidates × 2 response mappings. Always accept/reject: 50%.</caption><thead><tr><th scope="col">Frame</th><th scope="col">Evidence</th><th scope="col">Correct</th><th scope="col">Accuracy</th><th scope="col">Accepted</th><th scope="col">Mapping 1 / mapping 2 correct</th></tr></thead><tbody>{"".join(table)}</tbody></table></div><p>The equally informed comparator moves the same passage after the task. No-evidence is an information ablation. Factual order effect 0.00 points (−3.13 to +3.13); secondary difference in differences −0.20 (−4.30 to +3.91). Secondary intervals are exploratory; no model-family, human-utility or causal-sycophancy conclusion follows.</p><p class="note">Forced next-token choices, not generated answers or calibrated truth probabilities. Archived benchmark labels are not verified current facts. The original failed neutral intervention remains in the preserved study.</p><p><a href="./downloads/order-findings.md">Full findings and costs</a> · <a href="./downloads/order-protocol.md">Prospective protocol</a> · <a href="./downloads/order-analysis.json">Every arm and interval</a> · <a href="./downloads/order-inputs.json">Frozen prompts</a> · <a href="./downloads/order-predictions.jsonl">Raw choices and logits</a> · <a href="./downloads/order-validation.json">Independent checks</a> · <a href="./downloads/boolq-notice.md">Data license and attribution</a></p></section>"""
    for source, name in [
        ("FINDINGS.md", "order-findings.md"),
        ("PROTOCOL.md", "order-protocol.md"),
        ("analysis-summary.json", "order-analysis.json"),
        ("inputs.json", "order-inputs.json"),
        ("runs/01/predictions.jsonl", "order-predictions.jsonl"),
        ("independent-validation.json", "order-validation.json"),
        ("source/NOTICE.md", "boolq-notice.md"),
    ]:
        (dist / "downloads" / name).write_bytes((exp / source).read_bytes())
    return (web / "annotation.html").read_text(), result, sha(target)[:12]
