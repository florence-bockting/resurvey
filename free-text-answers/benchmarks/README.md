# Benchmarks

Each notebook compares methods for one step of the workflow. This page keeps the results, also for methods that we do not use.

## Allocate answers to themes

Question `skill2` (2026), test set of 147 hand-coded answers from 60 respondents. Date: 2026-12-28. Notebook: [theme-allocation.qmd](theme-allocation.qmd).

| Method | Model | Precision | Recall | F1 | Same themes | Decision |
| :-- | :-- | --: | --: | --: | --: | :-- |
| Local LLM | `llama3.1:8b` | 0.81 | 0.87 | 0.84 | 78% | Candidate for the pipeline |
| Embedding similarity | `paraphrase-multilingual-MiniLM-L12-v2` | 0.65 | 0.74 | 0.69 | 63% | Tested, not used for this step |

Precision, recall, and F1 are micro averages. "Same themes" is the share of answers with exactly the themes of the hand coding.

Limits: one person coded the test set, with some help from an AI assistant. The LLM scores are probably too high. A second coder has not coded the test set yet.

The workflow still uses embeddings to find clusters.

## Add a benchmark

1. Create a notebook in this folder. Name it after the step that it tests.
2. Import the shared functions from `freetext.py`.
3. Add a row for each method to this page, with the model, the date, and the decision.
4. Use hand-coded development answers to choose between models. Use the test set only for the final check.
