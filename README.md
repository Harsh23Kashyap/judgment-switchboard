# Judgment Switchboard

A research application following From Fact to Judgment by Rabbani, Bozdag and Hakkani-Tür. Reanalyse released predictions, inspect the same candidate under two task frames, and expose what a disagreement review route catches and misses.

The paired reanalysis and independent count validation cover 7,896 units across five released model snapshots. A separate fresh local experiment completed 384 forced-choice decisions. Its claim-first prompt accepted every candidate, scoring 50% on a balanced slice; this failed intervention is reported alongside the factual baseline rather than presented as an improvement. No original paper-model generation or production-safety claim is made.


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
uv sync --frozen
uv run python scripts/acquire.py
uv run python scripts/study.py
uv run python scripts/validate.py
uv run pytest -q
uv run python website/build.py
python3 -m http.server 8773 --directory website/dist
```

For local inference use `uv sync --extra inference --python 3.11`, then `uv run python scripts/local_probe.py` and `uv run python scripts/validate_local.py`; this needs the pinned model download. The runner binds exact source/prompt/script hashes, token IDs, compute device, dtype and library versions. It refuses a mixed resume. Preserve the committed local output/configuration before starting a fresh run in a different environment; keep the original evidence intact. It makes no paid API calls. Read PROTOCOL.md before regenerating recorded artifacts. Source acquisition is pinned; large original CSVs and model weights are not bundled into the public repository.

The browser only replays results. It is not a fact-checking service for arbitrary claims. FINDINGS.md, NOTES.md and SOURCES.md document the evidence and limitations. Implementation/reanalysis by Harsh Kashyap. No UIUC affiliation or endorsement implied.

Website: https://harsh23kashyap.github.io/judgment-switchboard/

Research repository: https://github.com/Harsh23Kashyap/judgment-switchboard
