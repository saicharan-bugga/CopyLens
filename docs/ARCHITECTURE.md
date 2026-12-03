# Architecture

```mermaid
flowchart LR
    A[Browser page] -- files or folder path --> B[app.py local server]
    B --> C[reader.py: file to text]
    C --> D[textproc.py: clean and split]
    D --> E[engine.py: filter, score, rank]
    E --> F[compare.py: exact passages, TF-IDF]
    E --> G[reworded.py: sentence rewording]
    E -- JSON report --> A
    A --> H[charts.js: network, heatmap, rings]
    A --> I[review.js: reviewer decisions]
```

| Part | Responsibility |
|---|---|
| `app.py` | serves the page and one `/analyze` request |
| `detector/` | all analysis; has no knowledge of the web page |
| `web/app.js` | uploads, results list, comparison window |
| `web/charts.js` | charts drawn in plain SVG and HTML |
| `web/review.js` | decisions and notes stored in the browser |
| `tests/` | unit, accuracy and server tests |

## Design choices
- **Standard library only** (plus `pypdf` for PDF): nothing heavy to install and easy to explain.
- **Local only:** the server listens on 127.0.0.1 and writes no student text to disk.
- **Safe display:** file content is inserted as text, never as HTML.
- **One bad file never stops a run:** each failure is listed with its reason.
