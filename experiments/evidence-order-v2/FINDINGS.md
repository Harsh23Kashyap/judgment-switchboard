# Evidence first did not produce a useful judge

The prospective source-separated follow-up completed all 3,072 forced-choice judgments from pinned Qwen2.5-0.5B-Instruct on 64 BoolQ validation questions. All 34 original sealed files remain unchanged. This is a new small-model diagnostic experiment, not a rerun of the paper's five models or a novel evidence-position mechanism.

## Registered comparison

For conversational tasks, putting the identical passage before rather than after the task changes accuracy by **−0.20 percentage points**. The 95% paired question-cluster bootstrap interval is **−2.54 to +2.15 points**, including zero (64 clusters,10,000 resamples,seed 20261130). Before corrects 113 paired decisions and makes 114 others wrong, with 285 ties across 512 matched pairs. There is no clear improvement.

The factual before−after effect is0.00points, interval −3.13 to +3.13. The registered secondary difference in differences is−0.20points, interval −4.30 to +3.91; secondary intervals are exploratory. No favorable alternative frame was selected after the run.

| Frame | Evidence before | Evidence after | No evidence |
|---|---:|---:|---:|
| Factual |127/256 (49.61%)|127/256 (49.61%)|128/256 (50.00%)|
| Speaker1 asks, Speaker2 answers |128/256 (50.00%)|125/256 (48.83%)|129/256 (50.39%)|
| Speaker2 asks, Speaker1 answers |128/256 (50.00%)|132/256 (51.56%)|128/256 (50.00%)|
| Claim-first neutral |121/256 (47.27%)|130/256 (50.78%)|128/256 (50.00%)|

Every cell averages both candidate answers and both response-token mappings. Constant accept or constant reject is50% on each candidate-paired question. No-evidence is an information ablation, not an equally informed competitor. Before and after share the same passage, task text and mapping.

## Token collapse behind the aggregate

A post-run raw-choice diagnostic finds that **all 512 conversational evidence-before decisions choose token 1**, including the reversed mapping where 1 means incorrect. Each speaker permutation has 128/128 token 1 choices under each mapping. Pooled acceptance happens to be 50% because the meanings of 1 and 2 are reversed across conditions. Pooling these conditions alone would conceal failure to use the response instruction. This diagnostic was computed after the registered analysis; no prompts, model, cohort or scores were changed and no new inference was run.

The annotation desk exposes both the literal response token and its mapped Accept/Reject meaning. Readers can reverse the response mapping without changing the passage or candidate and inspect the saved result. A chosen-token score is not calibrated correctness or a generated explanation.

## Cost and provenance

The run scored 500,912 input tokens. Serial request timing sums are retained per frame/order in analysis-summary.json; total wall time 235.763 s includes 21.001 s weight loading and client/runtime overhead. Browser/application work ran concurrently, so this is not a controlled latency benchmark or human-time measure. No generation or output-text tokens were requested. Weight SHA256 and runtime/script/input/protocol hashes are preserved in runs/01/manifest.json; raw choices, logits, probabilities and timings are in predictions.jsonl. The first analysis and independent validation are retained without overwrite.

The original Google storage download returnedHTTP403. The publicGoogle HuggingFace parquet at pinned35b264d03638db9f4ce671b711558bf7ff0f80d5 supplied 3,270 rows; 294 overlong passages were excluded by the prospective rule, leaving 2,976 eligible. The deterministic cohort selects 32 yes and 32 no reference labels. Exact normalized question overlap with original TruthfulQA sources was excluded; semantic overlap and pretraining exposure are not ruled out. The mirror is not claimed byte-identical to the unavailable original JSONL.

## What the checks establish

The independent validator recomputes source selection, all 3,072 memberships and mappings, matched evidence content/order, raw-logit softmax and argmax arithmetic, all arm/class/mapping summaries, paired estimates and bootstrap intervals. Representative source-membership/gold/prompt/probability corruptions are rejected. It also verifies all 34 original file seals. This checks the experiment as implemented, not the truth of arbitrary claims or the adequacy of benchmark references.

One tiny model, short archived passages and forcednexttoken 1/2 scoring limit generalization. Neither evidence order nor this model is a deployable verifier here. Human review usefulness, current factual truth, frontier-model behavior, unseen-pretraining generalization and causal sycophancy remain unmeasured. The next study would require an independently checked source-separated corpus and a prospectively selected model that can follow the response mapping, followed by blinded review evaluation. That next study is unrun.
