"""Functions that the prototypes and the benchmarks share."""

import os
os.environ.setdefault("OMP_NUM_THREADS", "4")  # 14 threads were about 5 times slower
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import hashlib, json, random, re
from functools import cache
from pathlib import Path

import numpy as np
import ollama
import pandas as pd
import yaml
from IPython.display import Markdown, display

ROOT = Path(__file__).parent
DATA = ROOT / "data"
CODING = ROOT / "coding"

SEED = 2026
EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
LLM = "llama3.1:8b"
QUESTION = (
    "What three skills would you like to acquire or improve to help your work as a "
    "Research Software Engineer / Research Software Developer? "
    "The skills can be technical and non-technical."
)

def table(df, **kw):
    display(Markdown(df.to_markdown(index=False, **kw)))

codebook = yaml.safe_load((CODING / "codebook.yml").read_text())
THEMES = list(codebook)


# Data and cleaning

def load_answers():
    """One row per answer, with the country of the respondent."""
    raw = pd.read_csv(DATA / "2026_skill2.csv", index_col=0).reset_index(drop=True)
    raw["answer_id"] = raw.index
    answers = raw[["answer_id", "row_id", "skill2"]].rename(columns={"skill2": "answer"})
    people = pd.read_csv(DATA / "2026_tf.csv", index_col=0, low_memory=False)
    country = people.socio1_0.set_axis("2026_" + people.index.astype(str))
    answers["country"] = answers.row_id.map(country)
    assert answers.country.notna().all()
    return answers

def split_respondents(df, n_test=60, seed=SEED):
    ids = sorted(df.row_id.unique())
    test = set(random.Random(seed).sample(ids, n_test))
    return df[~df.row_id.isin(test)].copy(), df[df.row_id.isin(test)].copy()

NO_CONTENT = re.compile(r"\W*(none|no|nope|n/?a|nothing|idk|don'?t know)?\W*", re.IGNORECASE)

def has_content(answer):
    return NO_CONTENT.fullmatch(answer) is None

def split_slash(answer, max_words=6, min_chars=4):
    if len(answer.split()) > max_words:
        return [answer.strip()]
    pieces = re.split(r"(\s*/\s*)", answer)
    parts, current = [], pieces[0]
    for sep, following in zip(pieces[1::2], pieces[2::2]):
        left, right = re.search(r"\S+$", current), re.match(r"\S+", following)
        short = left and right and min(len(left[0]), len(right[0])) < min_chars
        if short and " " not in sep:
            current += sep + following
        else:
            parts.append(current)
            current = following
    parts.append(current)
    return [p.strip() for p in parts if p.strip()]

def clean(df):
    df = df.assign(has_content=df.answer.map(has_content), part=df.answer.map(split_slash))
    df = df.explode("part", ignore_index=True)
    df["text"] = df.part.str.lower().str.split().str.join(" ")  # all later steps use this text
    return df


# Embeddings

@cache
def embedding_model():
    from sentence_transformers import SentenceTransformer
    from transformers.utils import logging
    logging.disable_progress_bar()
    return SentenceTransformer(EMBEDDING_MODEL)

def embed(texts, name):
    """Embed the texts once, then read them from disk."""
    key = hashlib.sha256(json.dumps([EMBEDDING_MODEL, texts]).encode()).hexdigest()[:12]
    path = DATA / "cache" / f"{name}-{key}.npy"
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        np.save(path, embedding_model().encode(texts, normalize_embeddings=True))
    return np.load(path)


# Themes: method A, embedding similarity

CONTENT_THEMES = [t for t in THEMES if t not in ("other", "no_content")]
MARGIN = 0.03  # to tune on hand-coded development answers

def allocate_embedding(texts, name):
    # Compare with each include term and example, and keep the best match per theme
    refs = [(t, r) for t in CONTENT_THEMES
            for r in codebook[t]["include"].split(", ") + [str(e) for e in codebook[t]["examples"]]]
    sim = embed(texts, name) @ embed([r for _, r in refs], "codebook").T
    owner = np.array([t for t, _ in refs])
    best = np.column_stack([sim[:, owner == t].max(axis=1) for t in CONTENT_THEMES])
    keep = best >= best.max(axis=1, keepdims=True) - MARGIN
    return {x: [t for t, k in zip(CONTENT_THEMES, row) if k] for x, row in zip(texts, keep)}


# Themes: method B, local LLM

def system_prompt():
    lines = [f"- {k}: {v['definition']} Includes: {v['include']}. Excludes: {v['exclude']}. "
             f"Examples: {'; '.join(map(str, v['examples']))}." for k, v in codebook.items()]
    return (
        "You code answers from a survey of research software engineers.\n"
        f"Survey question: {QUESTION}\n\nThemes:\n" + "\n".join(lines) + "\n\n"
        "Return the themes that the answer explicitly names. Most answers have exactly one theme. "
        "Add a second theme only if the answer names a second skill. "
        "Answers can be in any language. Reply in JSON."
    )

SCHEMA = {
    "type": "object",
    "properties": {"themes": {"type": "array", "minItems": 1, "maxItems": 4,
                              "items": {"type": "string", "enum": THEMES}}},
    "required": ["themes"],
}

def server_is_up():
    try:
        return any(m.model == LLM for m in ollama.list().models)
    except Exception:
        return False

def allocate_llm(texts):
    prompt = system_prompt()
    key = hashlib.sha256(json.dumps([LLM, prompt, SCHEMA]).encode()).hexdigest()[:12]
    path = DATA / "cache" / f"llm-{key}.json"
    saved = json.loads(path.read_text()) if path.exists() else {}
    missing = [t for t in texts if t not in saved]
    if missing and server_is_up():
        for i, text in enumerate(missing, 1):
            reply = ollama.chat(
                model=LLM, format=SCHEMA, keep_alive="10m",
                messages=[{"role": "system", "content": prompt},
                          {"role": "user", "content": f"Answer: {text}"}],
                options={"temperature": 0, "seed": SEED, "num_ctx": 4096},
            )
            saved[text] = list(dict.fromkeys(json.loads(reply.message.content)["themes"]))
            if i % 10 == 0 or i == len(missing):
                path.write_text(json.dumps(saved, ensure_ascii=False, indent=1))
    return {t: saved[t] for t in texts if t in saved}


# Results

def per_answer(parts, themes):
    p = parts.assign(themes=[themes.get(t, []) if ok else ["no_content"] for t, ok in zip(parts.text, parts.has_content)])
    return p.groupby(["row_id", "answer_id", "answer"]).themes.agg(lambda x: sorted({t for l in x for t in l})).reset_index()

# Names in the coding sheet that are more detailed than the codebook, or spelt differently
ALIASES = {
    "ci/cd": "devops", "cloud_computing": "infrastructure", "software_security": "infrastructure",
    "documentation": "writing", "database": "maths_data_science", "math_data_science": "maths_data_science",
    "legal": "funding_business", "outreach": "communication", "discipline_specific": "domain_knowledge",
    "self-organization": "self_organisation", "self_organization": "self_organisation", "programming_laguages": "programming_languages",
}

def load_hand_coding(file="test_to_code.csv"):
    """Read a coding sheet and translate its names to the codebook."""
    hand = pd.read_csv(CODING / file, dtype={"themes": str}).fillna({"themes": ""})
    hand["themes"] = hand.themes.map(lambda s: list(dict.fromkeys(ALIASES.get(t.strip(), t.strip()) for t in s.split(";") if t.strip())))
    unknown = {t for l in hand.themes for t in l} - set(THEMES)
    assert not unknown, f"Not in the codebook: {unknown}"
    return hand
