# Confessions

A confession booth that answers with a verse from Dante’s *Inferno*.

You speak through the grate. The other side replies with Longfellow’s English, chosen from scored fragments of the poem. The public site is static HTML, CSS, and JavaScript. The research pipeline that built the corpus lives in Python.

## The booth

Serve the `site` folder and open the local page. The booth loads `site/data/passages.json` with `fetch`, so it needs a local server.

```bash
cd site
python3 -m http.server 8765
```

Then open [http://127.0.0.1:8765](http://127.0.0.1:8765).

| Page | What it holds |
| --- | --- |
| `index.html` | The confession booth |
| `inferno.html` | A short note on the poem |
| `creator.html` | Anna Corrêa |
| `backend.html` | The scoring and retrieval formulas |

A confession is matched in the browser. The page infers themes and emotions from a lexicon, scores token overlap, and keeps a fragment when a theme, a word, or the inferred emotion matches. Short confessions prefer the curated 150. If nothing matches, a curated verse of grief, exile, memory, or love answers. The top three distinct openings are shown.

## Pipeline

The scripts expect to be run from `src/`. Paths are relative to that folder.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cd src
python download.py
python parse.py
python fragments.py
python embed.py
python score.py
python generate_embed_scored.py
python test_retrieval.py
```

1. `download.py` fetches Project Gutenberg eBook #1001, Longfellow’s *Inferno*.
2. `parse.py` strips the Gutenberg header and splits the poem into cantos and lines.
3. `fragments.py` cuts sliding windows of 3 to 6 lines, stride 2. That yields 9,236 fragments.
4. `embed.py` writes MiniLM embeddings for those fragments.
5. `score.py` labels emotion, theme, and literary quality, then keeps 150 curated passages with MMR.
6. `generate_embed_scored.py` embeds the scored corpus for retrieval.
7. `test_retrieval.py` opens an interactive loop: a confession is encoded with MiniLM and ranked by cosine similarity.

Emotion comes from `j-hartmann/emotion-english-distilroberta-base`. Embeddings come from `all-MiniLM-L6-v2`. Themes are the top 3 of 14 prompt embeddings.

Literary quality score, after min-max normalization:

```
LQS = 100 · (0.25 ê + 0.25 ĉ + 0.15 ŝ + 0.20 x̂ + 0.15 d̂)
```

Curation uses Maximal Marginal Relevance, λ = 0.75, |S| = 150, at most 6 fragments per canto.

## Layout

```
data/raw/                 Gutenberg text
data/processed/           lines, fragments, scores, embeddings
src/                      download, parse, fragment, embed, score, retrieve
src/data/curated/         the 150 MMR passages
site/                     static booth
site/data/passages.json   slim corpus used by the page
```

The site corpus keeps canto, line span, verse lines, emotion, tone, themes, LQS, and a curated flag. Fragment ids can collide across window sizes, so the page keys a passage by canto and start line.

## Source

The English is Henry Wadsworth Longfellow’s translation of Dante Alighieri’s *Inferno*, from [Project Gutenberg](https://www.gutenberg.org/ebooks/1001).
