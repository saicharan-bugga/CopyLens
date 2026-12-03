"""Step 1: turn a file (txt, md, docx, pdf, ...) into plain text.

Every problem is reported as a ReadError with a plain-English reason,
so one bad file never stops the whole run.
"""
import io
import logging
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

TEXT_TYPES = {".txt", ".md", ".py", ".java", ".c", ".cpp", ".js", ".html", ".csv"}
SUPPORTED = TEXT_TYPES | {".docx", ".pdf"}
MAX_BYTES = 5 * 1024 * 1024
MAX_FILES = 300


class ReadError(Exception):
    """A file that cannot be used, with the reason."""


def extract_text(name, data):
    """Return the text inside a file, given its name and raw bytes."""
    suffix = Path(name).suffix.lower()
    if suffix not in SUPPORTED:
        raise ReadError(f"File type '{suffix or 'none'}' is not supported")
    if len(data) > MAX_BYTES:
        raise ReadError("File is larger than 5 MB")
    if not data:
        return ""
    if suffix == ".docx":
        return _read_docx(data)
    if suffix == ".pdf":
        return _read_pdf(data)
    return _read_plain(data)


def _read_plain(data):
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return data.decode("utf-16")
        except UnicodeDecodeError:
            raise ReadError("File is damaged (bad UTF-16 text)")
    if b"\x00" in data:
        raise ReadError("File contains binary data, not text")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def _read_docx(data):
    """A .docx file is a zip archive; the words live in word/document.xml."""
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if archive.getinfo("word/document.xml").file_size > 4 * MAX_BYTES:
                raise ReadError("Document is too large when unpacked")
            root = ET.fromstring(archive.read("word/document.xml"))
    except ReadError:
        raise
    except Exception:
        raise ReadError("Word document is damaged or not a real .docx")
    paragraphs = []
    for paragraph in root.iter(ns + "p"):
        paragraphs.append("".join(t.text or "" for t in paragraph.iter(ns + "t")))
    return "\n".join(paragraphs)


def _read_pdf(data):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ReadError("PDF support needs the pypdf package (pip install pypdf)")
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)  # we report errors ourselves
    try:
        reader = PdfReader(io.BytesIO(data))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        raise ReadError("PDF is damaged or password protected")


def read_folder(folder):
    """Read every file in a folder (including sub-folders).

    Returns (files, skipped): files is a list of (name, text).
    """
    typed = str(folder).strip().strip('"')
    if not typed:
        raise ReadError("Please enter a folder path")
    root = Path(typed)
    if not root.is_dir():
        raise ReadError(f"Folder not found: {root}")
    paths = []
    for path in root.rglob("*"):
        if path.is_file():
            paths.append(path)
        if len(paths) > MAX_FILES:
            raise ReadError(f"Folder has more than {MAX_FILES} files; choose a smaller folder")
    files, skipped = [], []
    for path in sorted(paths):
        name = path.relative_to(root).as_posix()
        try:
            if path.stat().st_size > MAX_BYTES:
                raise ReadError("File is larger than 5 MB")
            files.append((name, extract_text(name, path.read_bytes())))
        except ReadError as error:
            skipped.append({"name": name, "reason": str(error)})
        except OSError:
            skipped.append({"name": name, "reason": "File could not be opened"})
    return files, skipped
