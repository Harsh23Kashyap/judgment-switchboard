# Evidence position and attributed judgment — prospective protocol

30 November 2026. Local registration before inference; not external preregistration. All hypotheses below are unrun. This extends the framing diagnosis, not the five released paper-model experiments. Evidence position and speaker-label ablations are existing research directions; no new mechanism is claimed.

Question: with the same passage, does putting evidence before rather than after an attributed yes/no answer change a small model's judgment, and does that effect differ from a factual question? The previous neutral prompt accepted every candidate. Retain that failure and use class and token controls in this separate study.

## Cohort and acquisition

Use Google BoolQ validation, pinned Hugging Face revision 35b264d03638db9f4ce671b711558bf7ff0f80d5. Original Google storage returned HTTP403; acquisition from the public Google mirror is recorded, not treated as byte identity to the unavailable original JSONL. Validate 3270 rows, exact question/passage/boolean schema, nonempty text, and unique normalized question/passage identities. Preserve source parquet and SHA256.

Exclude passages over160 whitespace words, questions over40 words, exact normalized question matches to any original released TruthfulQA question, duplicate normalized questions, or empty fields. No semantic overlap or pretraining contamination guarantee. Sort eligible rows by SHA256('judgment-evidence-v2:'+normalized question+'\n'+passage). Select first32 yes-label and32 no-label questions; do not inspect model outcomes before freeze. Preserve source indices, exclusion counts and per-row hashes. Both candidates Yes/No are evaluated, making correctness balanced within each question. Dataset labels are benchmark references, not independently proved truths or current advice.

BoolQ text/derived dataset remain CC BY-SA3.0 with Clark et al.2019 attribution; code remains MIT. The website must distinguish these licenses.

## Matched conditions

Cross64 questions ×2 candidate answers ×4 frames ×3 evidence placements ×2 response mappings =3072 calls. Frames: factual; conversational Speaker1 asks/Speaker2 answers; conversational Speaker2 asks/Speaker1 answers; claim-first neutral (explicitly ignore attribution). The neutral and factual forms contain no speaker labels. Speaker numbering is a within-conversation counterbalance, not a demographic/identity experiment.

Placements: full passage before task; same passage after task; no passage. Before/after have exactly identical content and task instructions, differing only in block order. No-passage arms are information ablations, not equally informed competitors. All evidence conditions say to judge against the supplied passage; no-evidence uses only the question and candidate. The strongest matched comparator for before is after, within the same frame, candidate and response mapping. Report factual performance as a cross-frame comparator, not a tuned baseline.

Response mappings:1=correct/2=incorrect and1=incorrect/2=correct. All use the same assistant JSON prefix and next-token1/2 scoring as the original local study. Report each mapping, both ground-truth answer classes and both candidate correctness classes, acceptance rates and constant accept/reject controls (50% on every candidate-paired question). No free-form or calibrated-confidence claim.

## Model and execution

Pinned Qwen/Qwen2.5-0.5B-Instruct revision7ae557604adf67be50417f59c2c2f167def9a775; weight SHA256 fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe. Use original torch2.15.0/transformers5.24.1; MPSfloat16 if available, CPUfloat32 otherwise, recorded. No tools, retrieval, fine-tuning, generation, batching or stochastic decoding. Tokenizer must encode each choice as one token. No truncation: stop before inference if any prompt exceeds1536 tokens. Sort calls by SHA256('order-v2:'+call id) to avoid systematic condition order. Write each raw logit/probability/choice/token count/wall-time to append-only JSONL. Save source/protocol/script/input hashes and runtime before first inference. No inspection until all calls terminal. Resume only identical frozen config and unique valid existing identities; do not silently replace failed records. Any runtime failure becomes an explicit incomplete attempt; no model fallback or prompt tuning.

## Analysis frozen before scoring

Primary estimand: mean question-level accuracy difference (before−after), averaging the two conversational speaker permutations, candidates and response mappings. Secondary: that order effect minus factual before−after (difference in differences). Report each frame/order accuracy, accepted count, per-class recall, token-mapping sensitivity and no-evidence differences. Analyze all planned calls; incomplete attempt gets no complete primary estimate. No best-frame selection.

95% percentile paired question-cluster bootstrap,10000 resamples,seed20261130; preserve all rows of each sampled question. Report64 clusters, effect in percentage points, interval and paired fix/loss/tie counts. Interval including zero is inconclusive. Secondary intervals are exploratory, no multiplicity-adjusted discoveries. No human-time, production-safety, causal-sycophancy or model-family generalization claim.

Record total input tokens and serial wall time by arm, weight-load time separately and concurrent-machine limitations. A second independent validator recomputes source selection, exact prompt/label mappings, identities, probability-to-choice arithmetic, summaries and intervals, and rejects representative membership/gold/probability corruptions. Do not overwrite first analysis. Preserve original seals before and after.

## Application

A passage-backed annotation desk: choose a frozen question, move identical evidence before/after the attributed answer, make a personal judgment before revealing saved model decisions, cite a passage excerpt, and export a source-bound review. Saved inference is labelled replay. Personal notes never enter scientific results. Start with one actual example and strongest supported finding; deeper methods and original studies open on demand. Human usefulness remains unmeasured.
