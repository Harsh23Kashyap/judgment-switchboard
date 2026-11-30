"""Preflight and execute the frozen forced-choice comparison once."""

import argparse
import hashlib
import json
import math
import platform
import subprocess
import time
from pathlib import Path

EXP = Path(__file__).resolve().parent
ROOT = EXP.parents[1]
MODEL = "Qwen/Qwen2.5-0.5B-Instruct"
REVISION = "7ae557604adf67be50417f59c2c2f167def9a775"
WEIGHT_SHA = "fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2) + "\n")
    tmp.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["preflight", "execute"])
    args = parser.parse_args()
    import torch
    import transformers
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from validate_inputs import main as check_inputs

    check_inputs()
    assert torch.__version__.split("+")[0] == "2.15.0"
    assert transformers.__version__ == "5.24.1"
    snapshot = Path(snapshot_download(MODEL, revision=REVISION, local_files_only=True))
    weights = snapshot / "model.safetensors"
    assert sha(weights) == WEIGHT_SHA
    tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
    ids = [tokenizer.encode(x, add_special_tokens=False) for x in ["1", "2"]]
    assert all(len(x) == 1 for x in ids)
    ids = [x[0] for x in ids]
    inputs = json.loads((EXP / "inputs.json").read_text())
    texts = [
        tokenizer.apply_chat_template(
            [{"role": "user", "content": c["prompt"]}],
            tokenize=False,
            add_generation_prompt=True,
        )
        + '{"chosen_answer": "'
        for c in inputs["calls"]
    ]
    lengths = [len(tokenizer.encode(text, add_special_tokens=True)) for text in texts]
    assert max(lengths) <= 1536, max(lengths)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    dtype = torch.float16 if device == "mps" else torch.float32
    manifest = {
        "schema": "evidence-order-execution/v1",
        "model": MODEL,
        "revision": REVISION,
        "weight_sha256": WEIGHT_SHA,
        "inputs_sha256": sha(EXP / "inputs.json"),
        "protocol_sha256": sha(EXP / "PROTOCOL.md"),
        "runner_sha256": sha(Path(__file__)),
        "analysis_sha256": sha(EXP / "analyze.py"),
        "validator_sha256": sha(EXP / "validate_results.py"),
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "python": platform.python_version(),
        "device": device,
        "dtype": str(dtype),
        "choice_token_ids": ids,
        "calls": len(texts),
        "max_input_tokens": max(lengths),
        "total_input_tokens": sum(lengths),
        "token_lengths_sha256": hashlib.sha256(
            json.dumps(lengths, separators=(",", ":")).encode()
        ).hexdigest(),
        "git_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "scoring": "Final next-token logits restricted to 1/2 after fixed assistant JSON prefix; ties choose1; no generated answer",
    }
    run = EXP / "runs/01"
    run.mkdir(parents=True, exist_ok=True)
    target = run / "manifest.json"
    if args.mode == "preflight":
        if target.exists():
            assert json.loads(target.read_text()) == manifest, (
                "Existing manifest differs"
            )
        else:
            save(target, manifest)
        print(
            json.dumps(
                {
                    "preflight": "PASS",
                    "calls": len(texts),
                    "max_input_tokens": max(lengths),
                    "total_input_tokens": sum(lengths),
                    "device": device,
                },
                indent=2,
            )
        )
        return
    assert target.exists() and json.loads(target.read_text()) == manifest, (
        "Run preflight on this exact committed client first"
    )
    assert (
        not (run / "state.json").exists() and not (run / "predictions.jsonl").exists()
    ), "Preserve the prior attempt; no implicit restart"
    state = {
        "status": "running",
        "recorded": 0,
        "expected": 3072,
        "manifest_sha256": sha(target),
    }
    save(run / "state.json", state)
    started = time.perf_counter()
    try:
        load_started = time.perf_counter()
        model = (
            AutoModelForCausalLM.from_pretrained(
                snapshot, local_files_only=True, dtype=dtype
            )
            .to(device)
            .eval()
        )
        if device == "mps":
            torch.mps.synchronize()
        load_seconds = time.perf_counter() - load_started
        with (run / "predictions.jsonl").open("x") as output:
            for index, (call, text, expected_length) in enumerate(
                zip(inputs["calls"], texts, lengths, strict=True)
            ):
                tokens = tokenizer(text, return_tensors="pt", truncation=False).to(
                    device
                )
                assert tokens.input_ids.shape[1] == expected_length
                tick = time.perf_counter()
                with torch.inference_mode():
                    logits = model(**tokens).logits[0, -1, ids].float().cpu()
                values = logits.tolist()
                probs = torch.softmax(logits, dim=0).tolist()
                assert all(math.isfinite(x) for x in values + probs)
                choice = 1 if probs[0] >= probs[1] else 2
                record = {
                    "id": call["id"],
                    "choice": choice,
                    "logits": values,
                    "probabilities": probs,
                    "input_tokens": expected_length,
                    "seconds": time.perf_counter() - tick,
                }
                output.write(json.dumps(record) + "\n")
                output.flush()
                state["recorded"] = index + 1
                if (index + 1) % 64 == 0:
                    save(run / "state.json", state)
                    print(f"Completed {index + 1}/3072 calls", flush=True)
        state.update(
            status="complete",
            model_load_seconds=load_seconds,
            total_wall_seconds=time.perf_counter() - started,
            predictions_sha256=sha(run / "predictions.jsonl"),
        )
        save(run / "state.json", state)
        print("Terminal complete:3072/3072; analysis remains separate", flush=True)
    except BaseException as error:
        state.update(
            status="incomplete",
            error_type=type(error).__name__,
            error=str(error),
            total_wall_seconds=time.perf_counter() - started,
        )
        save(run / "state.json", state)
        raise


if __name__ == "__main__":
    main()
