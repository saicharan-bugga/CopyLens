"""The /analyze request when CopyLens is hosted on Vercel."""
import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import run_request  # noqa: E402
from detector.reader import ReadError  # noqa: E402

MAX_BYTES = 4_400_000  # Vercel refuses requests and replies larger than 4.5 MB
MAX_FILES = 100


class handler(BaseHTTPRequestHandler):  # Vercel looks for this exact name
    def reply(self, status, data):
        content = json.dumps(data).encode()
        if len(content) > MAX_BYTES:
            status = 413
            content = json.dumps({"error": "The report is too large for the website. "
                                           "Compare fewer files, or run CopyLens on your computer."}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        if self.headers.get("Content-Type") != "application/json":
            return self.reply(404, {"error": "Not found"})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= MAX_BYTES:
                return self.reply(413, {"error": "Upload is too large (about 3 MB is the limit)"})
            body = json.loads(self.rfile.read(length))
            # Never let a visitor read folders on the server.
            if body.get("source") not in ("sample", "upload"):
                return self.reply(400, {"error": "Choose some files first"})
            if len(body.get("files") or []) > MAX_FILES:
                return self.reply(400, {"error": f"The website accepts up to {MAX_FILES} files"})
            self.reply(200, run_request(body))
        except ReadError as error:
            self.reply(400, {"error": str(error)})
        except (ValueError, KeyError, TypeError, AttributeError):
            self.reply(400, {"error": "The request could not be understood"})
        except Exception as error:
            print("Unexpected error:", repr(error), file=sys.stderr)
            self.reply(500, {"error": "Something went wrong while analysing"})
