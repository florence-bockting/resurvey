# A human-in-the-loop method for free-text survey answers

**Status: working draft, 2026-12-28.** The title is provisional.

This document has two uses. At the moment, it is our work plan: it splits the workflow from raw answers to themes into modules and submodules, and lists what is done, what is open, and what comes next. Later, it becomes the method paper: the text under "Approach" grows into the methods section, and the task lists are removed.

The document contains no benchmark scores and no answers from the test set, so the second coder can read it before coding. The scores are in `benchmarks/`, which the second coder should not open yet (see the [coding instructions](../coding/coding-instructions.md)).

## Next steps

| Step | Task | Module | Needs | Who |
| :-- | :-- | :-- | :-- | :-- |
| 1 | Code the 147 test answers a second time | V1 | A person who has not seen the results | |
| 2 | Agree on the scope: which questions, which survey years, which languages | 1 | Discussion | |
| 3 | Agree on the target: which agreement between coders, and between method and coders, is good enough | V2 | Discussion, before step 4 | |
| 4 | Calculate the agreement between the two coders, and discuss the differences | V1 | Steps 1 and 3 | |
| 5 | Revise the codebook, and fix version 1 | 3 | Step 4 | |
| 6 | Hand-code a set of development answers | V1 | Step 5 | |
| 7 | Compare models, prompts, and settings on the development answers | 4 | Step 6 | |
| 8 | Design the human review | 5 | Can start now, needs step 7 to finish | |
| 9 | Run the final evaluation once on the test set | V2 | Steps 7 and 8 | |

Four tasks do not depend on the coding and can run in parallel: the check for personal data (1.2), the pre-processing rules (1.3 and 1.4), the comparison of clustering settings (2.2), and the completeness check of the mapping (6.2).

## Introduction

### Problem

The International RSE Survey contains free-text questions. Free text is often the bottleneck of the analysis, and word clouds are not very informative without reasonable tokenisation and standardisation. The answers are difficult to analyse for several reasons:

- They contain typos, and abbreviations that make sense only in context.
- One answer can name several things, separated in different ways (comma, semicolon, slash, white space).
- Some answers have no content.
- The answers are in different languages (for example English, German, Spanish, and French).

### Goal

We want a method that finds themes in free-text answers and reports how many respondents name each theme. The method should support a human analyst as much as possible: it does the pre-processing and suggests themes. A human validates the suggestions and decides on the answers where the automated approach has difficulties.

### Principles

1. **A human decides.** A cluster or a label from a model is a suggestion. A theme is our decision.
2. **Everything runs locally.** We do not send answers to an external service.
3. **Every step can be repeated.** Each step is a function with fixed seeds, saved intermediate results, and recorded versions.
4. **We measure quality against human coding** on answers that the method has not seen.

### Open for the paper

- What is the contribution: the workflow, the software, the evaluation, or the findings on RSE skills?
- Who is the reader: people who analyse RSE surveys, or survey researchers in general?
- What does this method add to existing tools, for example BERTopic or CatLLM?
- Where do we want to publish, and who is an author?

## Overview of the workflow

The workflow takes the raw text answers to one question and returns a mapping: a table that gives the themes for each answer. This is an invented example:

| `answer_id` | `answer` | `themes` |
| :-- | :-- | :-- |
| 1 | Rust / time management | `programming_languages`, `self_organisation` |
| 2 | Project management | `project_management` |
| 3 | n/a | `no_content` |

```mermaid
flowchart TD
    RAW[/"Raw text answers"/] --> M1["1 Prepare the answers"]
    M1 -->|unique texts| M2["2 Find candidate themes"]
    M2 -->|described clusters| M3["3 Write the codebook"]
    M1 -->|unique texts| M4["4 Allocate themes"]
    M3 -->|codebook| M4
    M4 -->|suggested themes| M5["5 Review the suggestions"]
    M5 -->|final themes| M6["6 Build the mapping"]
    M1 -->|answer parts and flags| M6
    M6 --> OUT[/"Themes for each answer"/]
```

Modules 2 and 3 are inductive: the data suggest the themes. Module 4 is deductive: the themes are fixed, and the answers are sorted into them.

| Module | Submodules | Status |
| :-- | :-- | :-- |
| 1 Prepare the answers | 1.1 Load, 1.2 Personal data, 1.3 Content flag, 1.4 Split, 1.5 Normalise, 1.6 Language | Prototype, 1.2 and 1.6 missing |
| 2 Find candidate themes | 2.1 Embed, 2.2 Cluster, 2.3 Describe, 2.4 Read | Prototype, 2.4 has no written steps |
| 3 Write the codebook | 3.1 Decide on themes, 3.2 Write entries, 3.3 Fix a version | Draft, 20 entries |
| 4 Allocate themes | 4.1 Instruction, 4.2 Allocation, 4.3 Reply check | Prototype, 4.3 partly |
| 5 Review the suggestions | 5.1 Select, 5.2 Review, 5.3 Record | Not started |
| 6 Build the mapping | 6.1 Join, 6.2 Completeness check, 6.3 Save | Prototype for 6.1, the rest is missing |

The [validation](#validation) shows whether we can trust the mapping. It runs next to the workflow and is not a step in it.

We develop the method on one question from the 2026 survey (`skill2`):

> What three skills would you like to acquire or improve to help your work as a Research Software Engineer / Research Software Developer? The skills can be technical and non-technical.

The data have 1184 answers from 468 respondents in 33 countries. The answers are short: the median length is 2 words, and the longest answer has 37 words. All counts in the modules below come from the 1037 answers in the development set.

## Module 1: Prepare the answers

**Purpose.** Turn the raw answers into clean texts, without changing their meaning.

**Input and output.** Raw survey export → one row per answer part, with the respondent, the original answer, the cleaned text, and flags.

| Submodule | What it does | In the prototype |
| :-- | :-- | :-- |
| 1.1 Load the answers | Gives each answer an ID and keeps the respondent ID | `load_answers()` |
| 1.2 Check for personal data | Finds names, e-mail addresses, and phone numbers | Missing |
| 1.3 Flag answers without content | Marks answers such as "none" or "n/a" | `has_content()` |
| 1.4 Split answers into parts | Splits short answers at "/" | `split_slash()` |
| 1.5 Normalise and merge duplicates | Changes the text to lower case, removes extra spaces, and keeps each unique text once | `clean()` |
| 1.6 Detect the language | Adds the language of each answer | Missing |

**Approach.** The pre-processing is light, because embedding models need the original wording.

- We flag answers without content and do not delete them, because we need their number for the report.
- We split only answers with at most six words, because "/" usually means "or" in a long sentence. Names such as "CI/CD" stay together. We do not split at commas, because an answer can have several themes.
- We process each unique text only once. Duplicates still count, because several people can give the same answer.
- At the moment, we do not correct typos and do not translate. Both are open questions.

In the development set, 3 answers have no content and 32 answers are split. This gives 1071 parts and 837 unique texts.

**Tasks**

- [x] 1.1, 1.3, 1.4, 1.5: Write a first version of each function
- [ ] 1.1: Report answers that the same respondent gave twice
- [ ] 1.2: Check the answers for personal data, for example with Presidio, and check a sample by hand
- [ ] 1.3: Check the flag again after the split, because a part can also have no content
- [ ] 1.4: Review the answers that the rules do not handle (`data/clean_dev.csv`, column `check`). The largest group is 139 texts with a possible list, for example with a comma or "and".
- [ ] 1.6: Detect the languages, and count the answers in each language

**Open questions**

- Which free-text questions and which survey years do we include?
- Does typo correction improve the result? It is an option to test, not a default.
- Do we keep the answers in their original language, or translate everything into English first? Translation allows us to use English models, but it can change the meaning of short answers. The translation model has to run locally.
- If we translate, which steps use the translation: only the clustering, only the allocation, or both?
- Do we split lists with rules, or does a language model do this better?
- What do we do with personal data: remove it, replace it, or exclude the answer?

**Done when** the rules are written down, each rule is a function, and we know how many answers each rule changes.

## Module 2: Find candidate themes

**Purpose.** Find groups of similar answers that suggest themes we did not expect.

**Input and output.** Unique texts → clusters with keywords and example answers.

| Submodule | What it does | In the prototype |
| :-- | :-- | :-- |
| 2.1 Embed the texts | Turns each unique text into a vector | `embed()` |
| 2.2 Cluster the vectors | Reduces the dimensions with UMAP and groups the vectors with HDBSCAN | `skill2-themes.qmd` |
| 2.3 Describe the clusters | Lists the typical words and some examples for each cluster | `skill2-themes.qmd` |
| 2.4 Read the clusters | A person notes what the answers in a cluster share, and looks at the outliers | Done informally, no written steps |

**Approach.** We use BERTopic ([Grootendorst, 2022](https://arxiv.org/pdf/2203.05794.pdf)), which combines the submodules 2.1 to 2.3. The embedding model is multilingual (`paraphrase-multilingual-MiniLM-L12-v2`). We remove stop words only for the keywords, after the clustering.

In the prototype, we compared HDBSCAN and k-means with two settings each, and embedded the answers with and without the survey question. We looked at the number of clusters, the share of outliers, and the stability across three random seeds. These numbers do not tell us which clusters are meaningful, so a person has to read them. The current settings give 35 clusters, and 83 of the 837 unique texts are outliers.

**Tasks**

- [x] 2.1, 2.2, 2.3: Run the first clustering, and compare settings
- [ ] 2.1: Compare at least one other multilingual embedding model
- [ ] 2.2: Choose the settings, and write down the reason
- [ ] 2.2: Move the clustering from the notebook into a function
- [ ] 2.4: Read a random sample of answers from each cluster, and note whether they share a meaning
- [ ] 2.4: Decide what happens with outliers

**Open questions**

- Do we need clusters for every new question, or only when no codebook exists?
- Do answers in different languages with the same meaning end up in the same cluster, or do the clusters follow the language?
- Does it help to embed the answer together with the survey question?
- Can a local language model suggest names for the clusters, or does this influence the person who reads them?

**Done when** a second person can follow the written steps from the texts to a list of described clusters.

## Module 3: Write the codebook

**Purpose.** Define the themes, so that people and models can use them in the same way.

**Input and output.** Described clusters and our own reading → `coding/codebook.yml`.

| Submodule | What it does | In the prototype |
| :-- | :-- | :-- |
| 3.1 Decide on the themes | A person merges clusters that share a meaning and separates clusters that mix meanings | Done by hand, decisions not recorded |
| 3.2 Write the entries | Gives each theme a name, a definition, what it includes, what it excludes, and examples | `codebook.yml` |
| 3.3 Fix a version | Gives the codebook a version number and records later changes | Missing |

**Approach.** A cluster is a suggestion, and a theme is our decision. The [codebook](../coding/codebook.yml) has 18 themes, plus `other` and `no_content`. An answer can have several themes. The same file is the guide for the human coders and part of the prompt for the language model.

The first coder used some names that are more detailed than the codebook. At the moment, `freetext.py` translates these names into codebook themes (`ALIASES`).

**Tasks**

- [x] 3.2: Write a first draft
- [ ] 3.1: Record which clusters lead to which theme
- [ ] 3.1: Decide for each of the more detailed names: a theme of its own, or part of an existing theme
- [ ] 3.2: Revise the definitions on which the two coders disagree
- [ ] 3.3: Fix version 1, and record later changes with a version number
- [ ] 3.3: Update the existing hand coding after each change of the codebook

**Open questions**

- How do we get from clusters to themes in a way that another person can repeat?
- How detailed should the themes be? Do we need two levels, with more detailed themes below the main ones?
- Who decides when the coders do not agree on a definition?

**Done when** version 1 is fixed and the agreement between the coders reaches the target for each theme that we report.

## Module 4: Allocate themes

**Purpose.** Suggest one or more themes for each text.

**Input and output.** Unique texts and codebook → a list of suggested themes for each text.

| Submodule | What it does | In the prototype |
| :-- | :-- | :-- |
| 4.1 Build the instruction | Turns the codebook and the survey question into a prompt | `system_prompt()` |
| 4.2 Allocate the themes | Sends each text to the local language model and saves each reply | `allocate_llm()` |
| 4.3 Check the replies | Allows only names from the codebook, and finds missing or contradictory replies | `SCHEMA` checks the names, the rest is missing |

**Approach.** We tested two methods that need no training data:

- **Local language model.** `llama3.1:8b` reads the codebook and the text, and returns a list of themes. It runs in Ollama with temperature 0. A JSON schema allows only names from the codebook, and one to four themes per text.
- **Embedding similarity.** Each text gets the theme with the most similar codebook text, plus any theme that is almost as similar (`allocate_embedding()`). This method does not need 4.1.

In the first comparison, the language model agreed better with the hand coding than embedding similarity. It is therefore our candidate, but the choice is not final.

**Tasks**

- [x] 4.1, 4.2: Implement both methods
- [ ] 4.1: Compare prompts on development answers
- [ ] 4.2: Compare other local models on development answers
- [ ] 4.2: Compare the allocation of original and translated answers on development answers that are not in English
- [ ] 4.2: Tune the margin for embedding similarity on development answers
- [ ] 4.2: Decide whether to test methods that learn from hand-coded answers (SetFit, a fine-tuned model)
- [ ] 4.2: Record the exact version of each model, not only its name
- [ ] 4.3: Run the language model several times, and count the answers that change
- [ ] 4.3: Check that `other` and `no_content` never occur together with another theme

**Open questions**

- Should the model see the full original answer when it codes a part? At the moment, it sees only the part.
- Which local models do we compare, and does a larger or newer model improve the allocation enough to justify the longer run time?
- Does the model work equally well in all languages, or does it need translated answers?
- Which prompt works best: with or without examples, and with all themes at once or one theme at a time?
- Which hardware can we expect from users? This limits the size of the model.
- Do we use one model, or several models that have to agree? [Soria (2026)](https://ideas.repec.org/p/osf/socarx/gjvcf_v1.html) reports good results for local models that agree unanimously.

**Done when** we have chosen one method on the development answers and written down the reason.

## Module 5: Review the suggestions

**Purpose.** Let a person correct the suggestions where it matters most.

**Input and output.** Suggested themes → final themes, with a record of who changed what.

| Submodule | What it does | In the prototype |
| :-- | :-- | :-- |
| 5.1 Select answers for review | Finds the suggestions that are probably wrong | Missing |
| 5.2 Review the answers | A person confirms or changes the themes | Missing |
| 5.3 Record the decision | Saves the suggestion and the final themes next to each other | Missing |

**Approach.** This module is central to our goal, but we have not started it. The analyst should not have to read every answer. Submodule 5.1 therefore needs a rule. Possible signals are:

- Two methods or two models give different themes.
- The language model gives different themes in repeated runs.
- The answer gets the theme `other`, or several themes.
- The theme had low scores in the evaluation.

**Tasks**

- [ ] 5.1: Test which signals find the wrong suggestions, with the hand-coded development answers
- [ ] 5.2: Decide how the analyst reviews the answers, for example in a CSV file or a small app
- [ ] 5.2: Measure how much time the review takes, and how much it improves the result
- [ ] 5.3: Save the suggestion and the final decision next to each other

**Open questions**

- How many answers can we ask an analyst to review?
- Does the analyst see the suggestion? This saves time, but it can influence the decision.
- Does the analyst review unique texts or full answers?

**Done when** an analyst can review the selected answers, and we know what the review improves.

## Module 6: Build the mapping

**Purpose.** Bring the themes back from the unique texts to the original answers.

**Input and output.** Answer parts, flags, and final themes → one table with the themes for each answer.

| Submodule | What it does | In the prototype |
| :-- | :-- | :-- |
| 6.1 Join the themes to the answers | Combines the themes of all parts of an answer, and gives flagged answers the theme `no_content` | `per_answer()` |
| 6.2 Check the completeness | Makes sure that each raw answer occurs once and has at least one theme | Missing |
| 6.3 Save the mapping | Writes the table with the versions of the method and the codebook | Missing |

**Approach.** The language model codes unique texts, but we need themes for answers. We therefore go back in two steps: from the unique text to each part, and from the parts to the answer. When two parts have the same theme, it counts once.

At the moment, `per_answer()` gives an answer an empty list when the model did not code its text, for example because the server was not running. There is no warning, so submodule 6.2 is important. The prototype also saves the themes only for each unique text (`data/results_dev.csv`), and not for each answer.

**Tasks**

- [x] 6.1: Write a first version of the function
- [ ] 6.1: Decide what happens when one part has the theme `other` or `no_content` and another part has a real theme
- [ ] 6.2: Stop with an error when an answer is missing or has no theme
- [ ] 6.3: Define the output table (respondent, answer, flags, cluster, themes, and method version)
- [ ] 6.3: Save the mapping for each answer

**Open questions**

- Does the table have one row per answer, or one row per answer and theme?
- How do we show the cluster, when the parts of one answer are in different clusters?

**Done when** one command turns the raw answers and a codebook into a complete mapping, apart from the review by a person.

## Validation

The validation compares the mapping with human coding. We separate the test set before module 2, so that the test answers do not influence the clusters or the codebook. The split is by respondent, so no person is in both sets: the development set has 408 respondents and 1037 answers, and the test set has 60 respondents and 147 answers (`split_respondents()`).

### V1: Hand coding

**Input and output.** Codebook and a sample of answers → hand-coded development answers and hand-coded test answers.

**Approach.** Two people code the test set independently, without conferring and without an AI assistant. We measure their agreement for each theme with Cohen's kappa. Afterwards, we resolve the differences by discussion, and the result is the reference coding.

The first coder has finished the test set, with some help from an AI assistant. This makes the independent second coding especially important.

We use the development answers to choose models, prompts, and settings. We use the test answers once, at the end. The hand-coded development answers do not exist yet.

**Tasks**

- [x] Split the data into a development set and a test set
- [x] Write the [instructions](../coding/coding-instructions.md) for the second coder
- [x] First coding of the test set
- [ ] Second coding of the test set
- [ ] Calculate the agreement for each theme, before we compare any model with the new reference
- [ ] Resolve the differences, and save both original codings
- [ ] Draw and code a development sample

**Open questions**

- How many development answers do we code, and do both coders code them?
- Many themes are rare in a sample of 60 respondents. Do we code more answers, or draw a sample with more answers from rare themes?
- We corrected a few test labels after we had seen the first scores. Do we keep this test set after the second coding, or use it for development and draw a new one?

**Done when** both sets have a reference coding, and we can report the agreement between the coders for each theme.

### V2: Evaluation

**Input and output.** Reference coding and mapping → scores, errors, and limits.

**Approach.** For each theme, we report precision, recall, F1, and Cohen's kappa. We also report the share of answers that get exactly the same themes as in the reference. The agreement between the two human coders helps us to read these scores.

Our results are shares of respondents, so we also need to know how much errors in the allocation change these shares. [Von der Heyde et al. (2025)](https://arxiv.org/abs/2506.14634v2) found such changes for language models.

**Tasks**

- [x] Write a notebook that calculates the scores
- [ ] Set the target before we see new results
- [ ] Add intervals to the scores, because the test set is small
- [ ] Compare the share of respondents for each theme with the reference
- [ ] Report separate scores for test texts that also occur in the development set
- [ ] Read all errors, and describe the patterns
- [ ] Compare the scores between languages, if there are enough answers

**Open questions**

- What do we do with a theme that does not reach the target: merge it, code it by hand, or report it with a warning?
- Do we evaluate the automated suggestions (module 4), the result after human review (module 5), or both?

**Done when** we have run the final evaluation once and reported all scores, also the weak ones.

## After the workflow

These tasks use the mapping or extend the workflow. They are not needed to produce it.

**Reporting**

We count each respondent once per theme and report the share of respondents. The shares add up to more than 100%, because a respondent can name several themes. The draft notebook also shows themes that occur together, and differences between countries with 95% intervals. It has a panel only for countries with at least 20 respondents, and this value is provisional.

- [x] Try out figures
- [ ] Choose the figures and tables for a standard report
- [ ] Add the uncertainty from the allocation, because the intervals do not include it at the moment
- [ ] Set rules for small groups and for quoting answers
- Open: May we show original answers in a public report? A quote together with a country can identify a person.
- Open: Who uses the results, and which comparisons do they need?

**Reuse**

At the moment, the question, the file names, and the codebook are written into `freetext.py`. For a new question, a user should have to change only a configuration and the codebook.

- [ ] Move the question, the files, and the models into a configuration
- [ ] Write tests for the pre-processing rules
- [ ] Try the method on a second question, and write down what we had to change
- [ ] Write a guide for analysts
- Open: Where does the code live, and how does it connect to the repro-book?
- Open: Can we reuse a codebook for the same question in another year? What happens when new themes appear?

## Limitations

We already know these limits, and the paper has to discuss them:

- We developed the method on one question with very short answers. It may work differently for long answers.
- The codebook reflects the decisions of the people who wrote it.
- Some codebook examples also occur word for word in the test set, because many answers are only one or two words long. The language model sees these examples in its prompt, so these answers are easier for it.
- The survey does not represent all RSEs, so the shares describe the respondents.

## From modules to paper

| Section of the paper | Modules |
| :-- | :-- |
| Data | 1 |
| Method | 1 to 6 |
| Evaluation | V1 and V2 |
| Application: skills that RSEs want to learn | Reporting |
| Software and reproducibility | Reuse |

Before we submit, we check each citation against the original source. The full reading list is in the [problem specification](problem-specification.md).

## Data

[RSE Survey longitudinal dataset](https://doi.org/10.5281/zenodo.21258278), Software Sustainability Institute, CC BY 4.0.
