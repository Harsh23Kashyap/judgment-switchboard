# Evidence-order follow-up

The registered experiment is complete. Read FINDINGS.md for the negative result and token-mapping diagnostic; PROTOCOL.md and the pre-inference commits distinguish prospective decisions from post-run interpretation. The original five-model reanalysis and failed neutral intervention remain separate and unchanged.

Validate without making model calls:

```sh
uv run --with pyarrow==26.0.1 python experiments/evidence-order-v2/verify_release.py
uv run python website/build.py
uv run python website/verify_annotation.py
node --test website/annotation-model.test.mjs
```

The frozen independent validator writes a first receipt once. verify_release.py repeats it in a disposable copy and compares its report with the preserved first receipt, leaving the originals untouched. Google BoolQ acquisition uses the pinned public Google mirror; source/NOTICE.md retains attribution, adaptations and CC BY-SA 3.0 licensing. PyArrow26.0.1 reads the retained parquet. Original released CSV sources are acquired by scripts/acquire.py and checked against their pinned hashes.

Optional new inference requires a separate copy with a new attempt directory and an explicit new protocol. The current runner refuses to restart or overwrite the preserved attempt. Do not rerun it to improve a score. The original run used torch2.15.0/transformers5.24.1 on MPSfloat16 with the pinned0.5B weight hash,3072 calls and no truncation. It scored next-token 1/2 logits after a fixed assistant prefix, not generated model answers. Input and script hashes bind the saved manifest.

The local annotation desk is an application draft, pending full native QA and publication. It supports64 source-bound questions and all 3,072 registered conditions, exact passage excerpts, personal judgments and JSON/Markdown exports. Personal reviews stay in browser storage and never enter research scores. Saved benchmark references and model inference are distinct from human notes and current-world truth.
