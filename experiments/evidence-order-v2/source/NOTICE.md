# BoolQ data attribution and license

Question and passage text, benchmark answer labels, and derived selected rows/prompt dataset are adapted from BoolQ by Christopher Clark, Kenton Lee, Ming-Wei Chang, Tom Kwiatkowski, Michael Collins and Kristina Toutanova (2019), “BoolQ: Exploring the Surprising Difficulty of Natural Yes/No Questions,” NAACL. https://arxiv.org/abs/1905.10044

Original source: https://github.com/google-research-datasets/boolean-questions
Public Google mirror: https://huggingface.co/datasets/google/boolq/tree/35b264d03638db9f4ce671b711558bf7ff0f80d5

BoolQ is released under Creative Commons Attribution-ShareAlike3.0: https://creativecommons.org/licenses/by-sa/3.0/ and legal code https://creativecommons.org/licenses/by-sa/3.0/legalcode . This license applies to the copied benchmark text and adapted dataset, independently of this repository's MIT code license. Retain attribution, identify modifications, link this license and distribute adaptations under the same license. No author endorsement is implied.

Changes: selected a deterministic length-bounded balanced validation subset, paired Yes/No candidate answers, and wrapped unchanged passage/question text in experimental framing/order/response-mapping prompts. Source parquet is retained without intentional content modification. IDs, selection metadata and scientific records are added. Dataset passages are archived benchmark artifacts, not verified current-world facts.

Acquisition: the original storage URL returned HTTP403 on30November2026. The pinned Google Hugging Face parquet is used transparently instead; no assertion of original JSONL byte equivalence is made.
