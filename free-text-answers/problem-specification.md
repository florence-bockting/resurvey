# Analysing free-text survey answers

(This document is work in progress, a lot of things here might not be relevant
for the final product; its more a place of putting all the ideas together to
get started.)

## Introduction

For the analysis of the international RSE survey, I would like to have a method
for analysing the free-text answers. My philosophy sofar is that the method
should support a human analyst as much as possible by for example do already
the preprocessing, and provide suggestion for categorisation of free-text
answers to labels but a human is still needed in the loop for validation and for
deciding on topics where an automated approach has difficulties with the
labeling.

The data including the free-text answers can be found in this repo:
https://github.com/softwaresaved/RSE_survey_longitudinal/

As general workflow for this method development I see the following steps:

1. Document conceptual ideas:
    - preprocessing
    - select of an approach, etc.
2. Implement a prototype.
3. Validate prototype (against a hand-coded test set).
4. Contribute prototype to the actual pipeline.

## Problem with free-text answers

There are several challenges with free-text answers that we probably need first
to research a bit such that we consider the problematic cases during
pre-processing the data. Here I provide an initial list of things that I
struggeld with when analysing the free-text answers:

- typos in answers
- usage of abbreviations (which make only sense in the context)
- multiple answers in one line, splitted in different ways (comma, semicolon,
white space, etc.)
- nonsense answers, filling words
- different languages (German, English, Spanisch, French)

## Pre-processing

Before we apply an analysis method, we need to pre-process the sentences.
Pre-processing for embedding-based methods should be light: remove personal
data, flag empty answers, and handle duplicates, but keep the wording of the
answers intact. Every step below should be a function in code, so that we can
rerun it and see exactly what changed.

1. Keep the raw export untouched. Work on a copy and keep the respondent ID next to each answer, so every result can be linked back to the original row.
2. Remove personal data. Answers can contain names, e-mail addresses, or phone numbers. [Microsoft Presidio](https://microsoft.github.io/presidio/getting_started/getting_started_text) detects such entities (with spaCy models) and replaces or redacts them, and it runs locally. Automated detection can miss things, so check a sample by hand.
3. Flag answers without content. Mark empty answers, answers that are only punctuation, and answers such as "nothing" or "don't know" with a separate flag. Do not delete them: we need their number for reporting. Build the list of patterns from our own data, not from a generic list.
4. Detect the language, if the answers may be in more than one language. [Lingua](https://pypi.org/project/lingua-language-detector/1.3.5) is designed for short texts, even single words, and works offline. The fastText language identification models cover 176 languages ([fastText vignette](https://cran.r-project.org/web/packages/fastText/vignettes/language_identification.html)). The result decides which embedding model and stop word lists we can use.
5. Handle duplicates. Exact duplicates after normalising case and whitespace are usually real data: several people can write "more parking". Keep them, but embed each unique text only once and store how often it occurs. Duplicates from the same respondent (for example a form submitted twice) are a data problem and should be reported to me. For near duplicates, `paraphrase_mining()` in [sentence-transformers](https://www.sbert.net/examples/applications/paraphrase-mining/README.html) returns the most similar pairs of texts for review.
6. Do not remove stop words before embedding. The BERTopic documentation advises against it, because the embedding models need the full context ([quoted here](https://towardsdatascience.com/topic-modelling-in-business-intelligence-fastopic-and-bertopic-in-code-2d3949260a37)). Stop words are removed later, only for the topic keywords, with a `CountVectorizer` ([BERTopic tips and tricks](https://maartengr.github.io/BERTopic/getting_started/tips_and_tricks/tips_and_tricks.html)).
7. Treat typo correction as an option to test, not a default. Jiang et al. (2026) corrected 1,163 typos by hand as one condition, but they do not name a tool for it.
8. Consider adding the question to each answer. In the same study, each answer was embedded together with the survey question (for example "Question: What are the biggest challenges ... Answer: Income."), while the cleaned answer alone was used for the topic words. This contextual augmentation gave the largest gain in topic coherence ([Jiang et al., 2026](https://arxiv.org/pdf/2605.23093)).

## Finding themes: embeddings, clusters, and topics

To find themes we do not know in advance, we group answers that mean similar things and then name each group. A cluster is a group of answers found by the algorithm. A theme is what we call a cluster after a person has read it, checked it, and possibly merged or split it. The clusters are a suggestion; the themes are our decision.

BERTopic is the standard tool for this and it does well on short survey answers ([Jiang et al., 2026](https://arxiv.org/abs/2605.23093)). It works in four steps ([Grootendorst, 2022](https://arxiv.org/pdf/2203.05794.pdf)):

1. Embedding: a sentence-embedding model turns each answer into a vector, so that answers with similar meaning are close to each other.
2. Dimension reduction: UMAP reduces the vectors to a few dimensions, because clustering works poorly in high dimensions.
3. Clustering: HDBSCAN groups the reduced vectors. Answers that fit no group are labelled as outliers (topic -1).
4. Topic representation: class-based TF-IDF (c-TF-IDF) picks the words that are typical for each cluster. Optionally, a local LLM writes a short label from those words and a few typical answers.

Settings and choices that matter for us:

- Embedding model. The model has to support the language of the answers. The BERTopic FAQ points to the MTEB leaderboard for choosing a model, including by language ([FAQ](https://huggingface.co/kisejin/TopicModelingRepo/blob/main/BERTopic/docs/faq.md)). Jiang et al. used `all-MiniLM-L6-v2` (English); a larger embedding model alone did not improve coherence in their study.
- Reproducibility. UMAP is stochastic, so set `random_state` to get the same topics on every run ([FAQ](https://huggingface.co/kisejin/TopicModelingRepo/blob/main/BERTopic/docs/faq.md)). Compute the embeddings once and save them, so that you can try clustering settings without embedding again.
- Cluster size. `min_cluster_size` in HDBSCAN sets the smallest group that counts as a topic, and it changes the number of topics strongly. Try a few values and write down what each gives.
- Outliers. Outliers are expected. BERTopic can reassign them afterwards with `reduce_outliers()` and several strategies ([outlier reduction](https://huggingface.co/kisejin/TopicModelingRepo/blob/main/BERTopic/docs/getting_started/outlier_reduction/outlier_reduction.md)). Report how many answers were reassigned.
- Topic labels from a local LLM. BERTopic supports llama.cpp directly and any OpenAI-compatible endpoint, which includes Ollama running locally ([BERTopic v0.16](https://newsletter.maartengrootendorst.com/p/bertopic-what-is-so-special-about?open=false), [R vignette with Ollama](https://cran.nics.utk.edu/cran/web/packages/bertopicr/vignettes/topics_spiegel.Rmd)).

## From themes to codes

Once we agree on the themes, we write them into a codebook and assign every answer to one or more codes. Finding themes is inductive (the data suggest the categories); assigning codes is deductive (the categories are fixed and the data are sorted into them).

A codebook entry has a short name, a definition, what is included, what is excluded, and two or three real example answers. Add a code for answers without content and a code "Other". The CatLLM study found that detailed definitions with explicit inclusion and exclusion criteria mattered more than advanced prompting strategies ([Soria, 2026](https://ideas.repec.org/p/osf/socarx/gjvcf_v1.html)). A good codebook therefore improves both human and automated coding.

Methods for automated coding, from least to most effort:

| Method | Needs labelled data | Runs locally with | Notes |
| --- | --- | --- | --- |
| Zero-shot classification (NLI) | No | Hugging Face `transformers`, `pipeline("zero-shot-classification")` | Each code becomes a hypothesis such as "This example is {label}.", scored by an NLI model ([explanation](https://parallel.ai/ai/articles/zero-shot-classification)). Fast, but coarse. |
| Embedding similarity | No | `sentence-transformers` | Compares each answer with the code definitions. Measures topical closeness, which is not the same as the code being true for the answer. |
| Prompted local LLM | No (examples help) | Ollama with structured outputs | The codebook goes into the prompt, the answer must follow a JSON schema (for example a Pydantic model), temperature 0 ([Ollama docs](https://docs.ollama.com/capabilities/structured-outputs)). |
| SetFit | About 8 per code to start | `setfit` | Fine-tunes a sentence-transformer on a few labelled examples, without prompts ([SetFit](https://huggingface.co/blog/setfit)). |
| Fine-tuned BERT-type model | A few hundred | `transformers` | For open-ended survey answers, accuracy increased quickly with 200 to 400 hand-coded answers ([Gweon and Schonlau](https://arxiv.org/pdf/2209.06178v2)). |

What the studies report about LLM coding:

- Performance varies widely between models. On German survey answers, only a fine-tuned LLM reached satisfactory performance, and the effect of prompting depended on the model ([von der Heyde et al., 2025](https://arxiv.org/abs/2506.14634v2)).
- In the CatLLM tests with 21 models, all models assigned too many codes: precision was 40 to 50 percentage points lower than sensitivity. An ensemble of open-weight models that had to agree unanimously did better than the best single cloud model ([Soria, 2026](https://ideas.repec.org/p/osf/socarx/gjvcf_v1.html)).
- A local reasoning model (QwQ-32B in Ollama) was used to keep student survey data confidential; quantised, it needed about 20 GB of memory ([ICLEA conference paper](https://library.apsce.net/index.php/ICLEA/article/download/5519/5451/6691)). Model size decides which hardware we need.

Whichever method we pick, the test set (step 3 below) decides whether it is good enough.


## Build a prototype

The prototype should show that the method runs end to end on our data, not that
it is fast or complete. Keep it small and easy to change.

- Separate the test set first. Before you look at the data in detail, set aside the answers for the test set (step 3) and do not use them while you develop. Otherwise the test measures how well the method fits answers you already tuned it on.
- One function per step. Pre-processing, embedding, clustering, labelling, and coding should each be a function with clear inputs and outputs. These functions later move into the pipeline almost unchanged.
- Everything runs locally. Use local models only: `sentence-transformers` or `transformers` for embeddings and classifiers, and Ollama or llama.cpp for LLMs. Do not use hosted APIs such as the Hugging Face Inference Providers, because they send the answers to external servers.
- Save intermediate results. Store the embeddings and the cluster assignments, so that you can change one step without rerunning everything.
- Make runs reproducible. Fix random seeds (for example UMAP's `random_state`), set the LLM temperature to 0, and record the model names, model versions, and package versions for every run.
- Use one output table. One row per answer with: respondent ID, answer text, flags from pre-processing, cluster, code(s), and the method version that produced them. The same table format later feeds the evaluation and the pipeline.

Tutorials that are close to what we need:

- [BERTopic with Llama 2 via Ollama on customer reviews](https://towardsai.net/p/machine-learning/topic-modeling-on-customer-reviews-using-bertopic-and-llama2)
- [BERTopic v0.16 with llama.cpp](https://newsletter.maartengrootendorst.com/p/bertopic-what-is-so-special-about?open=false)
- [Ollama structured outputs with Pydantic](https://docs.ollama.com/capabilities/structured-outputs)
- [SetFit with 8 examples per class](https://www.philschmid.de/getting-started-setfit)
- [Zero-shot classification with Hugging Face](https://www.datacamp.com/tutorial/zero-shot-classification)

## Test the prototype

We use the automated codes only if they agree with careful human coding on
answers the method has not seen. The test set is that human coding.

Split the hand-coded answers into two parts. A development set is used while you improve the prototype (change definitions, prompts, settings). A test set is used once, at the end, for the final numbers. If we tune on the test set, its numbers are too optimistic.

Build the test set:

1. Draw a random sample of answers. If some codes are rare, a stratified sample may be needed (to discuss with me).
2. Two people code the sample independently with the codebook, without conferring. O'Connor and Joffe (2020) recommend at least two independent coders and report that typically 10% to 25% of the data are double-coded ([O'Connor and Joffe, 2020](https://discovery.ucl.ac.uk/10091273/1/1609406919899220.pdf)).
3. Measure agreement between the two humans first. Use a chance-corrected coefficient (Cohen's kappa for two coders, Krippendorff's alpha for more coders), not simple percentage agreement, and report it for each code. If humans do not agree on a code, the definition needs work before any model is tested on it.
4. Resolve disagreements by discussion or a third coder. The result is the reference coding.

Compare the method with the reference coding:

- Per code: precision, recall (sensitivity), and F1, plus Cohen's kappa between method and reference. In Python, `sklearn.metrics` has `classification_report` and `cohen_kappa_score`, and the `krippendorff` package computes [Krippendorff's alpha](https://pypi.python.org/pypi/krippendorff).
- Shares of codes: compare the share of each code from the method with the share from the reference. Von der Heyde et al. (2025) found that LLM coding changed these shares, and our results are reported as shares.
- Over-coding: CatLLM found that all tested models assigned too many codes ([Soria, 2026](https://ideas.repec.org/p/osf/socarx/gjvcf_v1.html)), so look at precision in particular.
- Stability: run LLM-based coding at least twice and check that the codes are the same.
- Errors: read the answers the method got wrong and describe the patterns.

For the themes from clustering there is no reference coding. Automated coherence scores (such as NPMI) have not been validated against human judgement for neural topic models ([Hoyle et al., 2021](https://arxiv.org/abs/2107.02173)), so they cannot replace reading. Read a random sample of answers per cluster and note whether they share a meaning.

On thresholds: the commonly cited kappa bands of Landis and Koch (1977) call 0.61 to 0.80 "substantial" and 0.81 to 1.00 "almost perfect" agreement, but they are based on opinion, not evidence ([Cohen's kappa](https://Www.wikipedia.org/wiki/Cohen%27s_kappa)). We set our own threshold in step 1, before coding starts.


## Reading list and tutorials

The following list is only a suggestion. It's not necessary to read everything
but provides perhaps ideas where to look into

| Source | What it covers | Type |
| --- | --- | --- |
| [Jiang, Liu, and Fisher (2026)](https://arxiv.org/pdf/2605.23093) | STM and BERTopic on short open-ended survey answers, pre-processing conditions, contextual augmentation | Paper |
| [von der Heyde, Haensch, Weiß, and Daikeler (2025)](https://arxiv.org/pdf/2506.14634) | LLM coding of German survey answers with a predefined codebook; performance, reliability, category bias | Paper |
| [Soria (2026), CatLLM](https://ideas.repec.org/p/osf/socarx/gjvcf_v1.html) | LLM pipeline for survey coding (explore, extract, classify), tested on 21 models, local ensembles | Paper and package |
| [Gweon and Schonlau](https://arxiv.org/pdf/2209.06178v2) | Fine-tuned BERT for coding open-ended answers; effect of the number of hand-coded answers | Paper |
| [NLP-assisted thematic analysis (University of Washington thesis)](https://digital.lib.washington.edu/researchworks/bitstreams/446da4d2-6a0a-4ed1-9189-7eea59a0cedc/download) | Six-stage workflow with expert judgement, about 4,600 student answers, BERTopic vs LDA | Thesis |
| [O'Connor and Joffe (2020)](https://discovery.ucl.ac.uk/10091273/1/1609406919899220.pdf) | Intercoder reliability: number of coders, share to double-code, coefficients, thresholds | Paper |
| [Braun and Clarke (2022)](https://uwe-repository.worktribe.com/OutputFile/7165036) | Conceptual and design thinking for thematic analysis; coding reliability, codebook, and reflexive approaches | Paper |
| [Hoyle et al. (2021)](https://arxiv.org/abs/2107.02173) | Why automated topic coherence scores do not replace human judgement | Paper |
| [Pew Research Center (2021)](https://www.pewresearch.org/decoded/2021/10/14/why-do-some-open-ended-survey-questions-result-in-higher-item-nonresponse-rates-than-others/) | Item nonresponse for open-ended questions | Article |
| [BERTopic tips and tricks](https://maartengr.github.io/BERTopic/getting_started/tips_and_tricks/tips_and_tricks.html) | Stop words after embedding, pre-computed embeddings | Documentation |
| [BERTopic FAQ (mirror)](https://huggingface.co/kisejin/TopicModelingRepo/blob/main/BERTopic/docs/faq.md) | Reproducibility, embedding model choice, outliers | Documentation |
| [BERTopic and Llama 2 via Ollama](https://towardsai.net/p/machine-learning/topic-modeling-on-customer-reviews-using-bertopic-and-llama2) | Topic labels from a local LLM | Tutorial |
| [BERTopic in R with local LLMs](https://cran.nics.utk.edu/cran/web/packages/bertopicr/vignettes/topics_spiegel.Rmd) | The same workflow from R via reticulate, Ollama, or LM Studio | Tutorial |
| [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs) | JSON schema output with Pydantic | Documentation |
| [SetFit getting started](https://www.philschmid.de/getting-started-setfit) and [SetFit blog](https://huggingface.co/blog/setfit) | Few-shot classifier from 8 examples per class | Tutorial |
| [Zero-shot classification](https://www.datacamp.com/tutorial/zero-shot-classification) | NLI-based classification with Hugging Face | Tutorial |
| [Paraphrase mining](https://www.sbert.net/examples/applications/paraphrase-mining/README.html) | Finding near duplicates with sentence-transformers | Documentation |
| [Presidio getting started](https://microsoft.github.io/presidio/getting_started/getting_started_text) | Detecting and removing personal data in text | Documentation |
| [Lingua](https://pypi.org/project/lingua-language-detector/1.3.5) | Language detection for short texts, offline | Documentation |
