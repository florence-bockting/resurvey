# Instructions for the second coder

Thank you for coding the answers a second time. We compare your themes with those of the first coder. The agreement shows how clear the codebook is, and how well an automatic method can do.

## What you code

The answers come from the International RSE Survey 2026. The question was:

> What three skills would you like to acquire or improve to help your work as a Research Software Engineer / Research Software Developer? The skills can be technical and non-technical.

You receive the file `test_to_code_coder2.csv`. It has 147 answers from 60 respondents, with one answer in each row. Some answers are not in English.

## Before you start

- Read the [codebook](codebook.yml). Each theme has a definition, examples, and a list of what it includes and excludes.
- Do not look at the coding of the first coder.
- Do not look at the folders `prototypes/` and `benchmarks/`. They show results.
- Do not use an AI assistant. We also test an AI method, so your coding must be independent of it.

## How to code

1. Read the answer.
2. Write the name of the theme in the column `themes`. Copy the name exactly from the codebook, for example `project_management`.
3. If the answer names two skills from different themes, write both. Put a semicolon between them.
4. If the answer names a skill that fits no theme, or if it is too vague, write `other`.
5. If the answer names no skill, write `no_content`.

Use `other` and `no_content` on their own, never with a second theme. Fill in every row, and do not change the other columns.

| Answer | `themes` |
| :-- | :-- |
| Requirements engineering | `project_management` |
| Unit tests and Rust | `testing; programming_languages` |
| More time for practice | `other` |
| None | `no_content` |

The answers in this table are illustrations. They are not in your file.

## When you finish

Save the file as CSV, and send it back to Florence. We then calculate the agreement for each theme, discuss the differences, and improve the codebook.

Please do not change the codebook while you code. If a definition is unclear, write it down for the discussion.
