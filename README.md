# CopyLens

**Assignment Similarity Detector.** CopyLens reads a folder of student submissions, compares every
pair, ranks them from most to least similar and highlights exactly what they share, so a teacher can
decide what it means.

**Live demo: https://copylens.vercel.app** &nbsp;·&nbsp; Click **Try sample data**.

![Upload page](docs/images/home.png)

## Contents

- [The problem and the solution](#the-problem-and-the-solution)
- [How to run it](#how-to-run-it)
- [How to use it](#how-to-use-it)
- [Try the demo data](#try-the-demo-data)
- [Technology used, and why](#technology-used-and-why)
- [How it works](#how-it-works)
- [Architecture](#architecture)
- [Error handling](#error-handling)
- [Privacy and security](#privacy-and-security)
- [Testing and accuracy](#testing-and-accuracy)
- [Questions and answers](#questions-and-answers)
- [Limitations and future work](#limitations-and-future-work)
- [Words used here](#words-used-here)

## The problem and the solution

A teacher with 60 submissions would have to check 1,770 pairs to find copying by hand. CopyLens does
this in seconds.

| Requirement (problem statement 10) | How CopyLens meets it |
|---|---|
| Read student submissions from a folder | Drag and drop, folder picker, file picker, or a folder path when run on your computer |
| Compare every pair and rank most to least similar | Every pair is scored for copied and reworded text, ranked and given a level |
| Highlight the matching passages | Side-by-side review with coloured passages and match-by-match navigation |
| Handle empty or very short files carefully | Set aside with a clear reason instead of being scored, so they raise no false alarm |

**Guidelines covered:** working functionality, error handling, a simple and usable interface, and
clear input (files) and output (ranked pairs, highlights, CSV, printout).

### Extra features

- Catches **reworded** sentences, not only exact copies
- Undoes and reports **disguises**: look-alike letters and invisible characters
- Ignores the assignment question and text shared by almost everyone
- **Similarity network** and **heatmap** that make copying groups visible
- Plain-English explanation for every score
- Reviewer **decisions and notes**, exported to CSV, plus print to PDF
- Animated logo intro, 3D scanning scene, keyboard shortcuts and phone layout

## How to run it

You need **Python 3** (developed and tested with Python 3.14).

```
git clone https://github.com/saicharan-bugga/CopyLens.git
cd CopyLens
pip install -r requirements.txt     # installs pypdf, needed only for PDF files
python app.py
```

The browser opens at http://127.0.0.1:8000. On Windows you can simply double-click `run.bat`.

| Problem | Fix |
|---|---|
| `python` is not recognised | Install Python from python.org and tick "Add to PATH", or try `py app.py` |
| Port 8000 is already used | `python app.py 8001` |
| PDF files are reported as unsupported | `pip install pypdf` |
| "Cannot reach the program" on the page | Check that `python app.py` is still running |

Nothing needs to be built or compiled, and there is no database.

## How to use it

1. **Add submissions.** Drop a folder on the page, press *Choose folder* or *Choose files*, or paste a
   folder path (local version only). One file per student, with the student's name as the file name.
2. **Adjust settings (optional).** Open *Detection settings*:

   | Setting | Meaning | Default |
   |---|---|---|
   | Assignment question or template | This text is ignored, so quoting the question is not copying | empty |
   | Shortest phrase that counts | How many words in a row must match (3 to 12) | 5 |
   | Minimum words to judge a file | Shorter files are set aside | 40 |
   | Ignore text shared by almost everyone | Skips headings and templates (needs 5 or more files) | on |

3. **Read the summary.** Files compared, pairs checked, pairs to review, and warnings about
   disguises, groups, short files and unreadable files.
4. **Explore.** In the network, each dot is a file and each line is shared text; a thicker line means
   a stronger match. Switch to the heatmap to see every file against every file.
5. **Compare a pair.** Press *Compare* to read both files side by side. Solid colours are exact
   copies; dashed underlines are reworded sentences.
6. **Decide.** Mark *Concern confirmed*, *Talk to students* or *Cleared*, and add a note.
7. **Export.** *Download CSV* for a spreadsheet, or *Print / Save PDF*.

**Keyboard shortcuts** in the review window: arrow keys move between matches, `[` and `]` move
between pairs, `Esc` closes.

**Supported files:** `.txt` `.md` `.docx` `.pdf` `.csv` `.py` `.java` `.c` `.cpp` `.js` `.html`

**Limits:** 5 MB per file, 30,000 words per file, 300 files per run.

![Results](docs/images/results.png)

## Try the demo data

*Try sample data* loads the `samples/` folder, where the right answers are known.

| File | What it is | What CopyLens should say |
|---|---|---|
| `asha.txt` | Original answer | Reference |
| `bharat.txt` | Asha's text with small edits | High, 82% copied |
| `charan.txt` | One section borrowed from Asha | Medium |
| `gita.txt` | Asha's text disguised with look-alike letters | 100% match, with a warning |
| `kiran.txt` | Asha's text with words swapped | 0% exact, but flagged as reworded |
| `deepa.txt`, `esha.txt`, `farhan.txt` | Independent work on the same topic | Not flagged |
| `harish_short.txt` | Six words | Set aside: too short |
| `indu_empty.txt` | Empty | Set aside: empty |
| `jay_damaged.pdf` | Broken file | Listed as unreadable; the run continues |

## Technology used, and why

| Part | Technology | Why |
|---|---|---|
| Analysis | Python standard library (`difflib`, `zipfile`, `unicodedata`) | Strong text handling, nothing heavy to install, every step can be explained |
| PDF reading | `pypdf` | The only outside Python package |
| Local server | Python `http.server` | One page and one request type do not need a framework |
| Interface | Plain HTML, CSS and JavaScript | No build step, works offline |
| Charts | Hand-written SVG | No chart library; full control |
| 3D scene | [three.js](https://threejs.org) | Browser 3D graphics |
| Fonts | Instrument Serif, Inter Tight, Archivo | Stored in the project so they work offline |
| Hosting | Vercel | Static pages plus one Python function |
| Tests | Python `unittest` | Built in |
| Version control | Git and GitHub | History of every change |

**Colours:** two themes, midnight sapphire (default) and royal crimson, switched with the two dots in
the top bar. Warning levels use red, orange, yellow and green, always with a symbol and a word, so
colour is never the only signal.

## How it works

```mermaid
flowchart LR
    A[Files] --> B[1 Read] --> C[2 Clean] --> D[3 Filter] --> E[4 Match] --> F[5 Score and rank] --> G[Report]
```

### 1. Read
Each file becomes plain text. A `.docx` file is a zip archive, and the words are read from the XML
inside it. PDFs are read with `pypdf`. Text files may be UTF-8, UTF-16 or Windows encoding.

### 2. Clean
Words are compared without capitals or punctuation, so `Water,` equals `water`. Each word remembers
its position, which is how highlighting works. Look-alike letters from other alphabets and invisible
characters hidden inside words are undone and reported. Genuine Telugu, Hindi, Russian or Greek
words are left as they are.

### 3. Filter
The assignment question is removed. With 5 or more files, phrases found in at least 70% of them are
removed. Files with fewer than 40 words of their own are set aside.

### 4. Match

**Exact passages.** Every 5-word phrase of one file is stored in a dictionary. Each phrase of the
other file is looked up, and a hit is stretched while the next words stay equal. The longest matches
are kept first, and no word is counted twice.

Small example (it only shows the idea; real files this short are set aside):

```
A: the sun warms the sea and water rises      (8 words)
B: today the sun warms the sea daily          (7 words)

Shared passage: "the sun warms the sea"       (5 words)
Share of A = 5/8 = 62%      Share of B = 5/7 = 71%      Score = the larger, 71%
```

**Reworded sentences.** For sentences that are not already mostly copied, very common words are
removed and endings are cut (`warms`, `warmed`, `warming` become `warm`). Two sentences are paired if
either:

| Rule | Condition |
|---|---|
| Same important words | At least 4 shared, and Jaccard overlap of 0.5 or more |
| Same word order | At least 3 important words shared, and sequence similarity of 0.6 or more |

**Vocabulary similarity.** TF-IDF gives rare words more weight than common ones, and cosine
similarity compares the two weighted word lists. It is shown only as a hint and never raises a level.

### 5. Score, rank and group

| Value | Meaning |
|---|---|
| Copied % | Words in exact passages, as a share of the file (the larger of the two files) |
| Reworded % | Words in reworded sentences not already counted as copied |
| Match strength | Copied % + half of Reworded %. Used for ranking |

| Level | Rule |
|---|---|
| **High** | 60% or more copied |
| **Medium** | 30% or more copied and reworded together, or 40 or more words in a row |
| **Low** | 10% or more copied or reworded |
| **Minimal** | Anything less |

High and Medium pairs are joined into **groups** using a method called union-find, so a ring of
students sharing one answer appears together.

More detail: [docs/ALGORITHM.md](docs/ALGORITHM.md).

## Architecture

```mermaid
flowchart LR
    A[Browser page] -- files --> B[app.py or api/analyze.py]
    B --> C[reader.py: file to text]
    C --> D[textproc.py: clean and split]
    D --> E[engine.py: filter, score, rank]
    E --> F[compare.py: exact passages, TF-IDF]
    E --> G[reworded.py: reworded sentences]
    E -- JSON report --> A
    A --> H[charts, review window, CSV]
```

| File | Job |
|---|---|
| `app.py` | Local web server; serves the page and answers `/analyze` |
| `api/analyze.py` | The same analysis on the hosted site |
| `detector/reader.py` | Reads files and folders |
| `detector/textproc.py` | Cleaning, disguise removal, splitting into words |
| `detector/compare.py` | Exact passage matching and TF-IDF |
| `detector/reworded.py` | Reworded sentence detection |
| `detector/engine.py` | The whole pipeline: filter, compare, score, rank, group |
| `web/index.html`, `style.css` | Page layout and design |
| `web/app.js` | Uploading, results list, comparison window, CSV |
| `web/charts.js` | Network, heatmap and score rings |
| `web/review.js` | Reviewer decisions and notes |
| `web/scene.js`, `effects.js` | 3D scene and page motion |
| `web/intro.js`, `intro.css` | Logo intro |
| `web/theme.js` | Sapphire and crimson theme switch |
| `tests/` | Automatic tests |
| `samples/`, `make_samples.py` | Demo files and the script that creates them |
| `benchmark.py` | Accuracy measurement |

### The request and the report

The page sends one request, `POST /analyze`, as JSON:

```json
{ "source": "upload",
  "files": [ { "name": "asha.txt", "data": "<base64>" } ],
  "settings": { "phrase_length": 5, "min_words": 40, "ignore_common": true, "question": "" } }
```

`source` can be `sample`, `upload` or `folder` (local only, with a `path`). The reply contains the
ranked `pairs` (scores, level, explanation and character positions to highlight), `groups`,
`set_aside`, `skipped`, `disguise_warnings` and the cleaned `texts`.

## Error handling

| Situation | What happens |
|---|---|
| Empty file or scanned image PDF | Set aside with the reason |
| Very short file | Set aside; identical short files are listed separately |
| Damaged or password-protected PDF, broken Word file | Listed as unreadable; other files still compared |
| Unsupported or binary file | Listed with the reason |
| File over 5 MB or 30,000 words | Not compared, with the reason |
| Two files with the same name | The second is numbered, for example `a.txt (2)` |
| Wrong folder path or no files | A clear message on the page |
| Fewer than two usable files | "Not enough files to compare" |
| Invalid setting values | Safe values are used instead |
| Unexpected error | An error message is returned and the server keeps running |

## Privacy and security

| | On your computer | Live demo |
|---|---|---|
| Where files go | They stay on your computer | Sent to the server, analysed, not saved |
| Folder path | Supported | Disabled, so visitors cannot read server folders |
| Limits | 300 files, about 28 MB per upload | 100 files, about 3 MB per upload |

- The local server listens only on `127.0.0.1` and rejects requests meant for other host names.
- It accepts only JSON requests, which stops other websites from quietly calling it.
- File contents are shown as text, never as HTML, so a submission cannot run code on the page.
- CSV values are protected against spreadsheet formula injection through file names.
- Reviewer decisions are stored only in your own browser.

For real student work, run it on your own computer.

## Testing and accuracy

```
python -m unittest -v      # 37 tests: matching, files, errors, server, hosted request, demo data
python benchmark.py        # accuracy on cases with known answers
```

**Real data:** 95 human-written short answers from a published research corpus (Clough and
Stevenson, University of Sheffield), each labelled by how it was written.

| How the answer was written | Flagged for review |
|---|---|
| Near copy | 17 / 19 (the other 2 share almost no text with the supplied source) |
| Light rewrite | 17 / 19 |
| Heavy rewrite | 12 / 19 |
| Not copied from the source | 0 / 38 false alarms |

**Built-in benchmark:** copy cases are caught 98% of the time on average, with no false alarms on 66
independent pairs. The hardest case, one word in four changed, is caught 310 times out of 360.

These sets are small and were looked at while tuning, so results on other work will differ. Full
notes: [docs/ACCURACY.md](docs/ACCURACY.md).

## Questions and answers

### About the idea

**What does the project do in one sentence?**
It compares every pair of submissions, ranks them by similarity and shows the shared passages.

**Who is it for?**
Teachers and evaluators who need to check many assignments quickly and fairly.

**Does it prove that a student cheated?**
No. It shows evidence. Two students may quote the same source, so a person must read the pair.

**What makes it different from a simple text comparison?**
It finds moved passages, catches rewording and disguises, ignores the question and common text,
refuses to judge very short files and explains each score.

**How is it different from tools like Turnitin or MOSS?**
Turnitin also checks against large outside databases, and MOSS is made for source code. CopyLens
compares a class's own submissions, is small, can run fully offline and is easy to understand.

### About the method

**Why 5-word phrases?**
With 1 or 2 words, ordinary phrases such as "of the" match everywhere. With 10, one changed word
hides copying. 5 is a balance, and it can be changed from 3 to 12.

**Why not compare files character by character or line by line?**
One added sentence at the top shifts everything. Phrase lookup finds shared text wherever it moved.

**What is Jaccard similarity?**
Shared words divided by all different words in the two sentences.

**What is TF-IDF with cosine similarity?**
Each word is weighted by how often it appears in a file and how rare it is across files. Cosine
measures how close two weighted lists are, from 0 to 100%.

**Why does vocabulary similarity not decide the level?**
Students writing on one topic naturally use similar words.

**Why take the larger of the two shares?**
If a short answer is entirely inside a long one, the long file's share is small but the case still
needs a look. Both shares are shown.

**Why does reworded text count only half in ranking?**
It is weaker evidence than identical words.

**Why not use machine learning or a language model?**
These rules are fast, work offline, need no training data and can explain every highlight. Language
model embeddings could catch deeper paraphrasing, and would be a next step.

**How fast is it? What is the complexity?**
N files give N(N−1)/2 pairs. Finding phrases is roughly proportional to file length. In a test on a
laptop, 100 files of 600 words (4,950 pairs) took a few seconds.

**How would you make it handle 10,000 files?**
Build one shared index from phrases to files so only pairs that share a phrase are compared, store
smaller fingerprints (winnowing), and run comparisons in parallel.

### About reliability

**How do you avoid false alarms?**
The question and widely shared text are removed, short files are not scored, vocabulary alone never
flags a pair, and the wording asks for review rather than accusing anyone.

**Is it 100% accurate?**
No tool is. Exact and lightly changed copies are caught well. Heavy rewriting is often missed.

**Can a student beat it?**
Yes: by rewriting completely, translating, or retyping from an image. Swapping some words, moving
paragraphs and hiding characters are handled.

**What if most of the class copied the same source?**
The 70% rule could treat it as a template. Switch off *Ignore text shared by almost everyone*.

**Can it tell who copied from whom?**
No. Text similarity has no direction.

**Does it work for Indian languages?**
Exact matching works for Unicode text such as Telugu and Hindi. Rewording detection is tuned for
English.

**Does it work for source code?**
It finds copied lines, but renaming variables reduces the match.

### About how it was built

**What were the main steps?**
Reading files, cleaning text, matching pairs, ranking and explaining results, building the interface,
then testing on files with known answers and on real labelled data.

**What was improved after testing?**
Testing on real answers showed that partly copied sentences were not checked for rewording. Checking
them and flagging from 30% copied plus reworded raised light rewrites caught from 13 to 17 of 19.

**Why no web framework or React?**
The app has one page and one request. Plain code keeps it offline, light and easy to explain. A much
larger product would justify a framework.

**Where is it hosted and how is it deployed?**
On Vercel: the `web/` folder is served as static files and `api/analyze.py` runs as a Python
function. To deploy a copy: `npx vercel deploy --prod`.

**Is there a database?**
No. Files are analysed in memory. Only reviewer decisions are kept, in the browser.

**Is the 3D animation the real analysis?**
No. It is an illustration. The analysis is done by the Python code in `detector/`.

## Limitations and future work

| Limitation | Possible improvement |
|---|---|
| Heavy paraphrasing and translation are not reliably detected | Sentence embeddings from a language model |
| Compares submissions with each other only | Search against web pages or past batches |
| Scanned PDFs have no readable text | Add OCR |
| Renamed variables reduce code matches | Compare code by its structure |
| Rewording detection is tuned for English | Language-specific word lists and stemming |
| Very large collections would be slow | Shared index, fingerprints and parallel processing |

## Words used here

| Word | Meaning |
|---|---|
| n-gram | A run of n neighbouring words |
| Stemming | Cutting word endings so related forms match |
| Stop words | Very common words such as "the" and "is" |
| Jaccard similarity | Shared items divided by all different items |
| TF-IDF | A word weight: frequent in this file but rare elsewhere counts more |
| Cosine similarity | How close two lists of weights point |
| Union-find | A quick way to merge linked items into groups |
| False alarm | Flagging work that was not copied |

## Credits

three.js is used under the MIT licence. Instrument Serif, Inter Tight and Archivo are used under the
SIL Open Font License. Licence files are included next to each. The accuracy corpus is by Clough and
Stevenson and is not included in this repository.
