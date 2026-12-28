# Free-text answers

This folder develops a method to find themes in the free-text answers of the International RSE Survey. The first question is on skills (`skill2`, 2026).

## Contents

| Path | Content |
| :-- | :-- |
| [concept/](concept/) | Problem specification, ideas, and meeting goals |
| [coding/](coding/) | Codebook, instructions for coders, and hand-coded test set |
| [prototypes/](prototypes/) | Drafts that try things out. They are not a clean pipeline. |
| [benchmarks/](benchmarks/) | Comparisons of methods, with one table of results |
| [freetext.py](freetext.py) | Functions that the prototypes and the benchmarks share |
| `data/` | Survey files, cache, and results. Git ignores this folder. |

## Set up

1. Install the Python packages with [uv](https://docs.astral.sh/uv/):

   ```bash
   uv sync
   source .venv/bin/activate
   ```

2. Download `2026_skill2.csv` and `2026_tf.csv` from the [survey repository](https://github.com/softwaresaved/RSE_survey_longitudinal/tree/main/2026). Put both files in `data/`.

3. Install [Ollama](https://ollama.com), and get the language model:

   ```bash
   ollama serve
   ollama pull llama3.1:8b
   ```

   Keep the server running in its own terminal. The notebooks save each reply, so later runs do not need the server.

## Run

Run the commands in this folder and in this order. The second notebook reads the results of the first.

```bash
quarto render prototypes/skill2-themes.qmd
quarto render prototypes/skill2-visualisation.qmd
quarto render benchmarks/theme-allocation.qmd
```

Quarto writes each HTML file next to its notebook. Git ignores the HTML files.

## Data

[RSE Survey longitudinal dataset](https://doi.org/10.5281/zenodo.21258278), Software Sustainability Institute, CC BY 4.0.
