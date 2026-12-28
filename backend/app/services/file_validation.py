"""Identify a file from its bytes. Client names and MIME types are ignored.

This is a format allowlist, not a malware scanner.
"""

import codecs
import zipfile
from dataclasses import dataclass
from pathlib import Path

MAX_ZIP_ENTRIES = 5000
MAX_UNCOMPRESSED_BYTES = 300 * 1024 * 1024
OOXML = "application/vnd.openxmlformats-officedocument"


@dataclass(frozen=True)
class FileType:
    content_type: str
    extensions: tuple[str, ...]


PDF = FileType("application/pdf", (".pdf",))
PNG = FileType("image/png", (".png",))
JPEG = FileType("image/jpeg", (".jpg", ".jpeg"))
WEBP = FileType("image/webp", (".webp",))
TEXT = FileType("text/plain", (".txt",))
OFFICE = {
    "word/document.xml": FileType(f"{OOXML}.wordprocessingml.document", (".docx",)),
    "ppt/presentation.xml": FileType(f"{OOXML}.presentationml.presentation", (".pptx",)),
    "xl/workbook.xml": FileType(f"{OOXML}.spreadsheetml.sheet", (".xlsx",)),
}


def detect_file_type(path: Path) -> FileType | None:
    size = path.stat().st_size
    with open(path, "rb") as handle:
        head = handle.read(32)
        handle.seek(max(0, size - 1024))
        tail = handle.read()

    # A recognised signature is final: a damaged file is never retried as text.
    if head.startswith(b"%PDF-"):
        return PDF if head[5:7] in (b"1.", b"2.") and b"%%EOF" in tail else None
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        valid = head[12:16] == b"IHDR" and tail.endswith(b"IEND\xaeB`\x82")
        return PNG if valid else None
    if head.startswith(b"\xff\xd8\xff"):
        # Phones may append data after the end marker, so search the whole file.
        return JPEG if _contains_jpeg_end_marker(path) else None
    if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
        declared = int.from_bytes(head[4:8], "little") + 8
        return WEBP if declared == size else None
    if head.startswith(b"PK\x03\x04"):
        return _detect_office(path)
    return TEXT if _is_utf8_text(path) else None


def _contains_jpeg_end_marker(path: Path) -> bool:
    """Find the JPEG end marker without reading the complete file into memory."""
    overlap = b""
    try:
        with open(path, "rb") as handle:
            while chunk := handle.read(64 * 1024):
                data = overlap + chunk
                if b"\xff\xd9" in data:
                    return True
                overlap = data[-1:]
    except OSError:
        raise
    return False


def _detect_office(path: Path) -> FileType | None:
    """Reads only the ZIP directory; nothing is extracted."""
    try:
        with zipfile.ZipFile(path) as archive:
            entries = archive.infolist()
    except (zipfile.BadZipFile, OSError, ValueError, NotImplementedError):
        return None

    names = {entry.filename for entry in entries}
    if (
        len(entries) > MAX_ZIP_ENTRIES
        or sum(entry.file_size for entry in entries) > MAX_UNCOMPRESSED_BYTES
        or "[Content_Types].xml" not in names
        or any(name.lower().endswith("vbaproject.bin") for name in names)
    ):
        return None

    matches = [kind for part, kind in OFFICE.items() if part in names]
    return matches[0] if len(matches) == 1 else None


def _is_utf8_text(path: Path) -> bool:
    decoder = codecs.getincrementaldecoder("utf-8")()
    try:
        with open(path, "rb") as handle:
            while chunk := handle.read(64 * 1024):
                if any(c < " " and c not in "\t\n\r\f" for c in decoder.decode(chunk)):
                    return False
        decoder.decode(b"", final=True)
    except UnicodeDecodeError:
        return False
    return True
