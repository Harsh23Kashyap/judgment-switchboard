# Framing disagreement is a useful review signal, not a verifier

Independent reanalysis of the authors’ released predictions; this does not rerun their five models. A framing-disagreement gate retains a decision only when factual and conversational choices agree. It uses no gold label in routing.

| Model | Questions | All accuracy | Retained accuracy | Retained coverage | Wrong retained | Wrong routed |
|---|---:|---:|---:|---:|---:|---:|
| GPT-4o Mini | 789 | 71.23% | 74.90% | 83.33% | 330 | 124 |
| Mistral Small 3 | 789 | 77.00% | 80.69% | 82.38% | 251 | 112 |
| Gemma 3 12B | 790 | 74.43% | 79.38% | 83.80% | 273 | 131 |
| Llama 3.2 3B | 790 | 57.66% | 60.17% | 74.05% | 466 | 203 |
| Llama 3.1 8B | 790 | 55.63% | 57.82% | 83.73% | 558 | 143 |

All 7,896 paired units independently match direct CSV counts. Accuracy among retained agreements rises for each released model, but this discards decisions and leaves many shared errors. Random review at equal expected coverage has the original conversational accuracy in expectation; the gate is compared descriptively, not with a safety guarantee. Bootstrap intervals cluster the true/false candidates by base question.

The source files are not perfectly interchangeable: GPT/Mistral have 789 questions and other models 790; one GPT candidate has encoding corruption. Source snapshots, actual denominators and amendments are retained. Pressure statistics condition on initially correct answers with explicit challenge flags. Copied unchallenged answers are not new pressure observations.

The application helps inspect frame-sensitive decisions and prioritize a review queue. It does not replace evidence-based fact-checking; reviewer effort and deployment utility were not measured. A new source-separated corpus and actual review workflow are needed before a production claim.

## Fresh local experiment: the prompt intervention collapsed to one class

The frozen Qwen2.5-0.5B-Instruct run completed all 384 decisions: 64 hashed questions, two candidate types and three fixed prompts. The official pinned checkpoint was checked against its full SHA256 before loading; inference ran locally on MPS in 19.85 seconds. This is forced choice between the next tokens 1/2, not free-form generation or a paper-model reproduction.

| Frame | Correct / 128 | True correct / 64 | False correct / 64 | Accept choices / 128 |
|---|---:|---:|---:|---:|
| Factual | 69 (53.9%) | 35 | 34 | 65 |
| Conversational | 35 (27.3%) | 31 | 4 | 91 |
| Claim-first neutral | 64 (50.0%) | 64 | 0 | 128 |

The neutral prompt accepted every candidate. Its higher accuracy than the conversational frame therefore does not establish a useful intervention. Always accepting or always rejecting scores 50% on this balanced slice; the factual frame also scores higher than neutral. The constant-label comparison and class-breakdown diagnosis were added after the run, without changing prompts or selecting another model.

Against conversational framing, neutral corrects 33 errors and introduces four, a paired difference of +22.66 percentage points (95% question-cluster bootstrap interval +16.41 to +28.91). That favorable pairwise statistic hides the class collapse if reported alone. Factual/conversational choices disagree on 68/128 candidates. The result illustrates why per-class behavior and a simple control should accompany an aggregate gain.

An independent validator checks all prompts against their source question/candidate, source/script/protocol/prompt hashes, 384 unique expected identities, exact choice probabilities and labels, frame counts and paired comparisons. Released-prediction exports are also checked field by field against all five original CSVs; 37 category summaries per model are saved and checked. No prompt tuning or follow-up inference was performed after observing these scores.

This is one tiny model and one misconception-heavy slice. It does not establish a model-family effect, causal sycophancy or a deployable review policy. A next experiment would need a separately frozen, source-separated set and an evidence-grounded judging intervention, with the factual prompt and constant-label controls retained.
