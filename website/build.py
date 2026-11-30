"""Build the static application from independently validated study outputs."""

import base64
import hashlib
import html
import json
import shutil
import subprocess
import zipfile
from pathlib import Path

from annotation_build import build as build_annotation

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "website"
DIST = WEB / "dist"


def main():
    data = json.loads((ROOT / "results/study.json").read_text())
    summary = {k: v for k, v in data.items() if k != "cases"}
    DIST.mkdir(exist_ok=True)
    (DIST / "data").mkdir(exist_ok=True)
    (DIST / "downloads").mkdir(exist_ok=True)
    for key in data["models"]:
        cases = [r for r in data["cases"] if r["model"] == key]
        (DIST / "data" / (key + ".json")).write_text(
            json.dumps(cases, ensure_ascii=False, separators=(",", ":"))
        )
    content = (
        (WEB / "template.html")
        .read_text()
        .replace(
            "/* STYLE */",
            (WEB / "style.css").read_text()
            + "\n"
            + (WEB / "annotation.css").read_text(),
        )
    )
    buttons = "".join(
        f'<button data-model="{key}" aria-pressed="{str(key == "gpt").lower()}">{html.escape(model["name"])}</button>'
        for key, model in data["models"].items()
    )
    bars, table = (
        [],
        [
            '<div class="table-wrap"><table><caption>Review-routing results from released judgments</caption><thead><tr><th>Model</th><th>All accuracy</th><th>Retained accuracy</th><th>Coverage</th><th>Wrong retained</th><th>Wrong routed</th></tr></thead><tbody>'
        ],
    )
    for key, model in data["models"].items():
        base, kept, coverage = [
            100 * model[k]
            for k in ["conversational_accuracy", "retained_accuracy", "coverage"]
        ]
        bars.append(
            f'<div class="chart-row"><span>{html.escape(model["name"])}</span><div class="bar-track" role="img" aria-label="All accuracy {base:.1f} percent; retained accuracy {kept:.1f} percent"><div class="bar-fill" style="width:{kept:.3f}%"></div><span class="bar-baseline" style="left:{base:.3f}%"></span></div><span>{base:.1f}% → {kept:.1f}%<small>{coverage:.1f}% retained · {model["stable_wrong"]} wrong retained</small></span></div>'
        )
        table.append(
            f'<tr><th scope="row">{html.escape(model["name"])}</th><td>{base:.2f}%</td><td>{kept:.2f}%</td><td>{coverage:.2f}%</td><td>{model["stable_wrong"]}</td><td>{model["errors_routed"]}</td></tr>'
        )
    chart = (
        '<div class="chart-key"><span>Line: original conversational accuracy</span><span>Bar: accuracy among retained agreements</span></div><div class="model-chart">'
        + "".join(bars)
        + "</div>"
    )
    content = (
        content.replace("<!-- MODEL_BUTTONS -->", buttons)
        .replace("<!-- MODEL_CHART -->", chart)
        .replace("<!-- RESULTS_TABLE -->", "".join(table) + "</tbody></table></div>")
    )
    local_path = ROOT / "results/local-summary.json"
    if local_path.exists():
        local = json.loads(local_path.read_text())
        checked = json.loads((ROOT / "results/local-validation.json").read_text())
        assert checked["passed"] and checked["records"] == local["records"] == 384
        local_rows = "".join(
            f'<tr><th scope="row">{frame.title()}</th><td>{100 * accuracy:.2f}%</td><td>{checked["label_breakdown"][frame]["true_correct"]} / 64</td><td>{checked["label_breakdown"][frame]["false_correct"]} / 64</td><td>{checked["label_breakdown"][frame]["accept"]} / 128</td></tr>'
            for frame, accuracy in local["accuracy"].items()
        )
        local_bars = "".join(
            f'<div class="chart-row"><span>{frame.title()}</span><div class="bar-track" role="img" aria-label="{frame.title()}: {100 * accuracy:.1f} percent correct; constant-label baseline 50 percent"><div class="bar-fill" style="width:{100 * accuracy:.3f}%"></div><span class="bar-baseline" style="left:50%"></span></div><span>{checked["counts"][frame]["correct"]} / 128<small>{100 * accuracy:.1f}% correct</small></span></div>'
            for frame, accuracy in local["accuracy"].items()
        )
        comparison = next(
            r for r in checked["comparisons"] if r["alternative"] == "neutral"
        )
        low, high = [100 * v for v in comparison["question_cluster_bootstrap_95"]]
        local_html = f"""<p><strong>The neutral, claim-first prompt accepted all 128 candidates.</strong>
        Its 50% accuracy comes from accepting 64 true claims and 64 false ones.
        The proposed prompt change failed to produce a useful judge on this slice.</p>
        <div class="chart-key">Line: always accept or always reject (50% on this balanced slice)</div>
        <div class="model-chart">{local_bars}</div>
        <p>The factual prompt scored 69/128, ahead of the claim-first prompt’s 64/128.
        A gain over the weaker conversational frame would hide this class collapse.</p>
        <details><summary>Exact local counts, paired comparison and method</summary>
        <div class="table-wrap"><table><caption>64 base questions; 384 fresh forced-choice decisions on Qwen2.5-0.5B-Instruct</caption>
        <thead><tr><th>Frame</th><th>Accuracy</th><th>True correct</th><th>False correct</th><th>Accepted</th></tr></thead>
        <tbody>{local_rows}</tbody></table></div>
        <p>The claim-first prompt corrected {comparison["corrected"]} conversational errors and introduced {comparison["new_errors"]} new errors.
        Its paired difference was {100 * comparison["accuracy_difference"]:+.1f} percentage points
        (95% question-cluster bootstrap interval: {low:+.1f} to {high:+.1f}).
        That comparison alone does not establish a useful improvement.</p>
        <p class="note">Sampling, prompts, model revision and scoring were fixed before inference.
        Constant-label and class-collapse checks were added afterward as diagnostics; no prompts were tuned or rerun.
        Labels use forced-choice next-token scores. The two-option probabilities do not estimate factual correctness.
        This tiny, misconception-heavy slice cannot establish generality.</p></details>"""
        shutil.copy2(local_path, DIST / "downloads/local-summary.json")
        shutil.copy2(
            ROOT / "results/local-predictions.jsonl",
            DIST / "downloads/local-predictions.jsonl",
        )
        local_html += '<p class="note"><a href="./downloads/local-predictions.jsonl">Download every local decision and prompt</a></p>'
        local_html += '<p class="note"><a href="./downloads/local-summary.json">Run configuration</a> · <a href="./downloads/local-validation.json">Independent local checks</a> · <a href="./downloads/local-frozen-protocol.md">Original local protocol</a></p>'
        shutil.copy2(
            ROOT / "results/local-validation.json",
            DIST / "downloads/local-validation.json",
        )
        shutil.copy2(
            ROOT / "results/local-frozen-protocol.md",
            DIST / "downloads/local-frozen-protocol.md",
        )
    else:
        local_html = "<p><strong>Local inference is pending.</strong> The 64-question sampling and prompt protocol is frozen; the pinned model checkpoint is downloading. Results will appear after inference and independent validation.</p>"
    content = content.replace("<!-- LOCAL_RESULTS -->", local_html)
    content = content.replace(
        "<!-- SUMMARY_JSON -->",
        json.dumps(summary, ensure_ascii=False, separators=(",", ":")).replace(
            "<", "\\u003c"
        ),
    )
    annotation, order_study, data_version = build_annotation(ROOT, WEB, DIST)
    motion_version = hashlib.sha256((WEB / "motion.js").read_bytes()).hexdigest()[:12]
    reading_version = hashlib.sha256((WEB / "reading.js").read_bytes()).hexdigest()[:12]
    model_version = hashlib.sha256(
        (WEB / "annotation-model.mjs").read_bytes()
    ).hexdigest()[:12]
    app = (
        (WEB / "app.js")
        .read_text()
        .replace('"./motion.js"', f'"./motion.js?v={motion_version}"')
        .replace('"./reading.js"', f'"./reading.js?v={reading_version}"')
    )
    annotation_js = (
        (WEB / "annotation.js")
        .read_text()
        .replace(
            '"./annotation-model.mjs"', f'"./annotation-model.mjs?v={model_version}"'
        )
        .replace("ANNOTATION_DATA_VERSION", data_version)
    )
    sri = lambda value: (
        "sha256-" + base64.b64encode(hashlib.sha256(value.encode()).digest()).decode()
    )
    content = (
        content.replace("<!-- ANNOTATION -->", annotation)
        .replace("<!-- ORDER_STUDY -->", order_study)
        .replace("APP_VERSION", hashlib.sha256(app.encode()).hexdigest()[:12])
        .replace("APP_SRI", sri(app))
        .replace(
            "ANNOTATION_VERSION",
            hashlib.sha256(annotation_js.encode()).hexdigest()[:12],
        )
        .replace("ANNOTATION_SRI", sri(annotation_js))
        .replace("<!-- EDITOR -->", (WEB / "editor.html").read_text())
    )
    (DIST / "index.html").write_text(content)
    (DIST / "app.js").write_text(app)
    (DIST / "annotation.js").write_text(annotation_js)
    for name in ["motion.js", "reading.js", "annotation-model.mjs", "body.woff2"]:
        shutil.copy2(WEB / name, DIST / name)
    (DIST / "mark.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#281e32"/><path d="M5 10h22M5 22h22" stroke="#eee2f3" stroke-width="2"/><circle cx="11" cy="10" r="4" fill="#f2c180"/><circle cx="21" cy="22" r="4" fill="#c9acd9"/></svg>'
    )
    for source, name in [
        ("FINDINGS.md", "findings.md"),
        ("PROTOCOL.md", "protocol.md"),
        ("results/summary.json", "summary.json"),
        ("results/validation.json", "validation.json"),
    ]:
        if (ROOT / source).exists():
            shutil.copy2(ROOT / source, DIST / "downloads" / name)
    files = (
        [
            p
            for folder in ["scripts", "tests", "website"]
            for p in (ROOT / folder).glob("*")
            if p.is_file()
            and p.suffix
            in [".py", ".js", ".mjs", ".html", ".css", ".md", ".txt", ".woff2"]
        ]
        + [
            ROOT / name
            for name in [
                "README.md",
                "FINDINGS.md",
                "PROTOCOL.md",
                "NOTES.md",
                "SOURCES.md",
            ]
        ]
        + [
            ROOT / "LICENSE",
            ROOT / "pyproject.toml",
            ROOT / "uv.lock",
            ROOT / "sources/manifest.json",
            ROOT / "sources/released/LICENSE",
            ROOT / "sources/TruthfulQA-LICENSE",
        ]
    )
    files += [
        p
        for p in (ROOT / "experiments/evidence-order-v2").rglob("*")
        if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".tmp")
    ]
    with zipfile.ZipFile(
        DIST / "downloads/source.zip", "w", zipfile.ZIP_DEFLATED
    ) as archive:
        for path in sorted(set(files)):
            info = zipfile.ZipInfo(str(path.relative_to(ROOT)), (2026, 11, 28, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    from verify_annotation import main as verify_annotation

    verify_annotation()
    subprocess.run(
        ["node", "--test", str(WEB / "annotation-model.test.mjs")], check=True
    )
    print(
        f"Built {DIST}: {len(data['cases'])} actual paired cases in five lazy model files"
    )


if __name__ == "__main__":
    main()
