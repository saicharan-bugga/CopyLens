# CopyLens

**Assignment Similarity Detector.** CopyLens reads a folder of student submissions, compares every
pair, ranks them from most to least similar and highlights what they share, so a person can decide
what it means.

**Live demo: https://copylens.vercel.app**

![Upload page](docs/images/home.png)

## The problem statement, covered

| Requirement | How CopyLens meets it |
|---|---|
| Read submissions from a folder | Drag and drop, folder picker, file picker, or a folder path when run on your computer |
| Compare every pair and rank them | Each pair is scored for copied and reworded text, ranked and given a level |
| Highlight matching passages | Side-by-side review with match-by-match navigation |
| Handle empty or very short files | Set aside with a reason instead of being scored, so they raise no false alarm |

## Features

**Detection**
- Finds exact copied passages, even when sentences are moved around
- Catches **reworded** sentences, not only exact copies
- Undoes and reports **disguises**: look-alike letters and invisible characters
- Ignores the assignment question and text shared by almost everyone
- Reads text, Markdown, Word (`.docx`), PDF, CSV and common code files

**Review**
- **Similarity network** and heatmap that make copying groups visible
- Plain-English explanation of why each pair got its score
- **Reviewer decisions** and notes, exported to CSV
- Print or save as PDF, keyboard shortcuts, phone layout

**Design**
- Animated logo intro (a click or key press skips it)
- 3D scanning scene built with [three.js](https://threejs.org)
- Plum `#381932` and milk `#FFF3E6` theme, with peach marking what the lens finds
- Instrument Serif, Inter Tight and Archivo typefaces, stored in the project so they work offline
- Motion is turned off for people who ask their device to reduce it

## Quick start

Needs Python 3. On Windows, double-click `run.bat`. Or in a terminal:

```
pip install -r requirements.txt     # only needed for PDF files
python app.py
```

The page opens at http://127.0.0.1:8000. Click **Try sample data** for a demo.

![Results](docs/images/results.png)

## Using it

1. Drop a folder of submissions onto the page, or choose files.
2. Optionally open **Detection settings** and paste the assignment question so quoting it is ignored.
3. Read the ranked pairs, or explore the network and heatmap.
4. Open **Compare** on a pair to read both files side by side.
5. Record your decision and download the CSV.

In the review window, the arrow keys move between matches, `[` and `]` between pairs, and `Esc` closes.

## How it works

1. **Read** each file as text. A damaged file is reported and the run continues.
2. **Clean** the text: ignore case and punctuation, and undo disguises.
3. **Filter** out the question, common text and files with fewer than 40 words of their own.
4. **Match** every pair: shared 5-word phrases are found and stretched into passages, then the
   remaining sentences are compared by their important words and word order.
5. **Rank** the pairs, group the strongest ones and explain each score.

| Level | Rule |
|---|---|
| High | 60% or more copied |
| Medium | 30% or more copied and reworded together, or a run of 40+ words |
| Low | 10% or more copied or reworded |
| Minimal | anything less |

Full details: [how it decides](docs/ALGORITHM.md).

## Running locally or online

| | On your computer | Live demo |
|---|---|---|
| Where files go | They stay on your computer | Sent to the server, analysed, not saved |
| Folder path | Supported | Not available |
| Limits | Up to 300 files, about 28 MB per upload | Up to 100 files, about 3 MB per upload |

For real student work, running it on your own computer is recommended.

## Built with

| Part | Technology |
|---|---|
| Analysis | Python standard library, plus `pypdf` for PDF files |
| Local server | Python `http.server` |
| Interface | Plain HTML, CSS, JavaScript and SVG |
| 3D scene | three.js |
| Hosting | Vercel (static pages and one Python function) |

## Project structure

```
app.py            local server
api/analyze.py    analysis request on the hosted site
detector/         reading, cleaning, matching, rewording and scoring
web/              page, styles, charts, review window, intro and 3D scene
samples/          demo submissions, including empty, short and damaged files
tests/            detection, server and hosting tests
docs/             notes on the algorithm, architecture and accuracy
benchmark.py      accuracy measurement
make_samples.py   recreates the demo files
```

## Tests and accuracy

```
python -m unittest -v      # 37 tests
python benchmark.py        # accuracy on cases with known answers
```

Measured on 95 real short answers from a published research corpus (Clough and Stevenson):

| How the answer was written | Flagged for review |
|---|---|
| Near copy | 17 / 19 (the other 2 share almost no text with the supplied source) |
| Light rewrite | 17 / 19 |
| Heavy rewrite | 12 / 19 |
| Not copied from the source | 0 / 38 false alarms |

On the built-in benchmark, copy cases are caught 98% of the time on average, with no false alarms on
66 independent pairs. These sets are small and were looked at while tuning, so results on other work
will differ. See [accuracy and limits](docs/ACCURACY.md).

## Limitations

- Heavy rewriting is often missed; complete paraphrasing and translation are not reliably detected.
- Reworded detection splits on `. ! ?` and is tuned for English.
- Submissions are compared with each other only, not with the internet.
- Files over 30,000 words or 5 MB are not compared.
- Scanned (image-only) PDFs need OCR, which is not included.
- In source code, renamed variables reduce the match.
- **A high score is a reason to read both files. It is not proof of copying.**

## Documentation

- [How it decides](docs/ALGORITHM.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Accuracy and limits](docs/ACCURACY.md)

## Credits

three.js is used under the MIT licence. Instrument Serif, Inter Tight and Archivo are used under the
SIL Open Font License. Licence files are included next to each.
