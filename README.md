# Assignment Similarity Detector

Reads a folder of student submissions, compares every pair, ranks them from most to least
similar and highlights the matching passages. It flags work for **human review**; it does not
decide that anyone cheated.

## Run it

On Windows, double-click `run.bat`. Or in a terminal:

```
pip install -r requirements.txt     # only needed for PDF files
python app.py
```

Needs Python 3 (tested on Python 3.14).

The page opens at http://127.0.0.1:8000. Click **Try sample data** for a demo.
Everything stays on your computer.

## What it does

| Requirement | How it is met |
|---|---|
| Read submissions from a folder | Choose a folder, choose files, or paste a folder path. `.txt .md .docx .pdf` and common code files. |
| Compare and rank all pairs | Shared-phrase matching gives "copied text %", sentence comparison gives "reworded %", TF-IDF cosine gives "vocabulary %". |
| Highlight matching passages | Full-screen side-by-side view; step through matches or click one to find its partner. |
| Handle empty or very short files | Set aside with a reason instead of being scored. Identical short files are mentioned. |

Extra safeguards:

- Ignores the assignment question, and text that appears in almost every submission.
- Undoes and reports disguises: look-alike letters from other alphabets and invisible characters.
- Flags sentences that were reworded to avoid exact matching.
- Shows an interactive similarity network, a heatmap and groups of files that share text.
- Drag and drop folders, light and dark themes, works on phone screens.
- Explains each result in plain English; exports CSV and prints to PDF.
- A damaged or unsupported file is listed with the reason; the rest are still compared.

## How it works

1. **Read** each file into text (`detector/reader.py`).
2. **Clean** it and split it into words, remembering each word's position (`detector/textproc.py`).
3. **Remove** the question and common phrases, then set aside files with too few words.
4. **Match** every pair: find phrases of 5 or more identical words, extend them as far as they
   match, and keep the longest ones without counting a word twice (`detector/compare.py`).
5. **Reworded sentences:** among sentences with no exact match, pair those sharing at least half
   of their important words (`detector/reworded.py`).
6. **Score** = matched words / the file's own words, using the larger of the two shares.
7. **Rank** by copied % plus half of reworded %, then **group** (`detector/engine.py`).

| Level | Rule |
|---|---|
| High | 60% or more copied text |
| Medium | 30% or more copied, or a run of 40+ words, or copied + reworded of 40% or more |
| Low | 10% or more copied or reworded |
| Minimal | anything less |

## Test it

```
python -m unittest -v
```

`python make_samples.py` recreates the demo files.

## Limitations

- Rewording is only caught when a sentence keeps about half of its important words.
  Complete paraphrasing, merged sentences and translation are missed.
- Reworded detection splits on . ! ? and is tuned for English.
- Compares submissions with each other only, not with the internet.
- Files over 30,000 words or 5 MB are not compared; a run is limited to 300 files.
- Scanned (image-only) PDFs need OCR, which is not included.
- For source code, renamed variables reduce the match.
- The level thresholds are chosen by judgement and should be tuned on real class data.
