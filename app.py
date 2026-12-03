"""CopyLens.  Run:  python app.py   then open http://127.0.0.1:8000

A small web server built only with Python's standard library.
It listens on this computer only, so student work is never uploaded anywhere.
"""
import base64
import json
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from detector.engine import analyze
from detector.reader import MAX_FILES, ReadError, extract_text, read_folder

BASE = Path(__file__).parent
PAGES = {
    "/": ("index.html", "text/html"),
    "/logo.svg": ("logo.svg", "image/svg+xml"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/charts.js": ("charts.js", "text/javascript"),
    "/review.js": ("review.js", "text/javascript"),
    "/scene.js": ("scene.js", "text/javascript"),
    "/effects.js": ("effects.js", "text/javascript"),
    "/vendor/three.module.js": ("vendor/three.module.js", "text/javascript"),
    "/vendor/three.core.js": ("vendor/three.core.js", "text/javascript"),
    "/intro.css": ("intro.css", "text/css"),
    "/intro.js": ("intro.js", "text/javascript"),
    "/theme.js": ("theme.js", "text/javascript"),
    "/fonts/instrument-serif.woff2": ("fonts/instrument-serif.woff2", "font/woff2"),
    "/fonts/inter-tight.woff2": ("fonts/inter-tight.woff2", "font/woff2"),
    "/fonts/archivo.woff2": ("fonts/archivo.woff2", "font/woff2"),
}
MAX_REQUEST = 40 * 1024 * 1024


def run_request(body):
    """Turn the browser's request into a report."""
    settings = body.get("settings") or {}
    source = body.get("source")
    if source == "sample":
        files, skipped = read_folder(BASE / "samples")
        question = (BASE / "sample_question.txt").read_text(encoding="utf-8")
        settings = {**settings, "question": question}
    elif source == "folder":
        files, skipped = read_folder(body.get("path", ""))
    elif source == "upload":
        uploads = body.get("files") or []
        if len(uploads) > MAX_FILES:
            raise ReadError(f"Too many files; the limit is {MAX_FILES}")
        files, skipped = [], []
        for item in uploads:
            try:
                data = base64.b64decode(item["data"])
                files.append((item["name"], extract_text(item["name"], data)))
            except ReadError as error:
                skipped.append({"name": item["name"], "reason": str(error)})
    else:
        raise ReadError("Choose some files first")
    if not files and not skipped:
        raise ReadError("No files were found")
    return analyze(files, settings, skipped)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, content, kind):
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def reply_json(self, status, data):
        self.reply(status, json.dumps(data).encode(), "application/json")

    def local_request(self):
        host = (self.headers.get("Host") or "").split(":")[0]
        return host in ("127.0.0.1", "localhost")

    def discard_body(self):
        """Read a refused request to its end, so the sender receives the answer instead of a dropped line."""
        try:
            left = min(int(self.headers.get("Content-Length", 0)), MAX_REQUEST)
        except ValueError:
            return
        while left > 0:
            chunk = self.rfile.read(min(left, 65536))
            if not chunk:
                break
            left -= len(chunk)

    def do_GET(self):
        page = PAGES.get(self.path.split("?")[0])
        if not page or not self.local_request():
            return self.reply(404, b"Not found", "text/plain")
        self.reply(200, (BASE / "web" / page[0]).read_bytes(), page[1])

    def do_POST(self):
        # Requiring JSON stops other websites from quietly calling this server.
        if (self.path != "/analyze" or not self.local_request()
                or self.headers.get("Content-Type") != "application/json"):
            self.discard_body()
            return self.reply_json(404, {"error": "Not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= MAX_REQUEST:
                return self.reply_json(413, {"error": "Upload is too large (about 28 MB is the limit)"})
            self.reply_json(200, run_request(json.loads(self.rfile.read(length))))
        except ReadError as error:
            self.reply_json(400, {"error": str(error)})
        except (ValueError, KeyError, TypeError, AttributeError):
            self.reply_json(400, {"error": "The request could not be understood"})
        except Exception as error:  # never let one failure crash the server
            print("Unexpected error:", repr(error), file=sys.stderr)
            self.reply_json(500, {"error": "Something went wrong while analysing"})

    def log_message(self, *args):
        pass  # keep the terminal quiet


def main():
    numbers = [a for a in sys.argv[1:] if a.isdigit()]
    port = int(numbers[0]) if numbers else 8000
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except (OSError, OverflowError):
        sys.exit(f"Port {port} cannot be used. Try:  python app.py 8001")
    address = f"http://127.0.0.1:{port}"
    print(f"CopyLens running at {address}  (Ctrl+C to stop)")
    if "--no-browser" not in sys.argv:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
