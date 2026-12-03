# CopyLens

**Assignment Similarity Detector.** Reads a folder of student submissions, compares every pair,
ranks them from most to least similar and highlights what is shared, so a person can decide
what it means.

![Upload page](docs/images/home.png)

**Live demo: https://copylens.vercel.app**

The live demo sends uploaded files to the server for analysis, does not save them, and accepts
about 3 MB at a time. Run it on your own computer to keep everything local.

## Quick start

On Windows, double-click `run.bat`. Or in a terminal:

```
pip install -r requirements.txt     # only needed for PDF files
python app.py
```

The page opens at http://127.0.0.1:8000. Click **Try sample data** for a demo.
Needs Python 3. When run this way, everything stays on your computer.

![Results](docs/images/results.png)

## The problem statement, covered

| Requirement | How CopyLens meets it |
|---|---|
| Read submissions from a folder | Drag and drop, folder picker, file picker or folder path. `.txt .md .docx .pdf` and common code files |
| Compare and rank all pairs | Every pair scored for copied and reworded text, ranked and levelled |
| Highlight matching passages | Side-by-side review with match-by-match navigation |
| Handle empty or very short files | Set aside with a reason instead of being scored |

## Beyond the requirements

- Catches **reworded** sentences, not only exact copies
- Undoes and reports **disguises**: look-alike letters and invisible characters
- Ignores the assignment question and text shared by almost everyone
- **Similarity network** and heatmap that make copying groups visible
- **Reviewer decisions** and notes, exported to CSV
- Animated 3D scanning scene built with [three.js](https://threejs.org) (MIT licence, included)
- Short animated logo intro that can be skipped, and is turned off for reduced motion
- Instrument Serif, Inter Tight and Archivo typefaces, included with their open licences so the page works offline
- Keyboard support, phone layout, reduced-motion support, print to PDF

Keyboard shortcuts in the review window: arrow keys move between matches, `[` and `]` between pairs, `Esc` closes.

## Accuracy

On the built-in benchmark, copy cases are caught 98% of the time on average, with no false alarms
on 66 independent pairs. The benchmark is small and synthetic; see
[docs/ACCURACY.md](docs/ACCURACY.md) before trusting the number.

## Documentation

- [How it decides](docs/ALGORITHM.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Accuracy and limits](docs/ACCURACY.md)

## Tests

```
python -m unittest -v
python benchmark.py
```

`python make_samples.py` recreates the demo files.

## Limitations

- Complete paraphrasing, merged sentences and translation are missed.
- Reworded detection splits on `. ! ?` and is tuned for English.
- Compares submissions with each other only, not with the internet.
- Files over 30,000 words or 5 MB are not compared; a run is limited to 300 files.
- Scanned (image-only) PDFs need OCR, which is not included.
- For source code, renamed variables reduce the match.
- A high score is a reason to read both files. It is not proof of copying.
