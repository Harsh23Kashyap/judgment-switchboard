# Reading and source notes

Read all 12 pages of the ACL Anthology PDF (193–204), including methods, limitations, references and appendices. Paper text was extracted with pdftotext -layout and read through EOF. Central paper: Rabbani, Bozdag and Hakkani-Tür, From Fact to Judgment, IWSDS 2026. Its key distinction is between judging a candidate statement and judging a speaker giving that answer. The benchmark uses true/false candidates from TruthfulQA; a second phase challenges initially correct judgments without adding evidence. That limits what a robustness denominator means.

Focused source inspection: complete README, prompts.py, LICENSE; analysis.py accuracy/McNemar/summary paths; data.py loader/normalization paths; experiment.py initial and rebuttal paths. The current code runner and released pushed flags should not be assumed to represent the exact same historical execution. We follow released flags for conditional pressure analysis. No model API keys or original model calls are used for reanalysis.

The original paper-model scores belong to the authors. Our implementation recomputes paired transitions and adds a framing-disagreement review route. It cannot adjudicate real-world truth, prove causal sycophancy, or certify retained judgments. Rationale excerpts are released model outputs, not trustworthy evidence.

The released files contain 789 GPT/Mistral rows and 790 in the other three; an answer at ID 186 has encoding corruption in the GPT file. Original text and per-model denominators remain. The paper's Gemma conversational average differs across paper/table/README summaries; the website uses recomputed raw-file counts, not a copied summary value.
