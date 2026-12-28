import io
import zipfile

import pytest

from app.services.file_service import clean_name
from app.services.file_storage import FileTooLarge, LocalFileStorage, StorageError
from app.services.file_validation import detect_file_type

PDF = b"%PDF-1.7\nbody\n%%EOF\n"
PNG = b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + b"\0" * 20 + b"IEND\xaeB`\x82"


def office(part, extra=()):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name in ("[Content_Types].xml", part, *extra):
            archive.writestr(name, "<x/>")
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (PDF, "application/pdf"),
        (PNG, "image/png"),
        (b"\xff\xd8\xff\xe0data\xff\xd9trailing", "image/jpeg"),
        (b"RIFF\x08\0\0\0WEBPdata", "image/webp"),
        ("مرحبا\n".encode(), "text/plain"),
        (office("word/document.xml"), "wordprocessingml"),
        (office("ppt/presentation.xml"), "presentationml"),
        (office("xl/workbook.xml"), "spreadsheetml"),
        (b"MZ\x90\x00\x03\x00", None),
        (b"\x7fELF\x02\x01\x01\x00", None),
        (b"%PDF-1.7 truncated", None),
        (b"\x89PNG\r\n\x1a\n plain text", None),
        (b"PK\x03\x04 broken", None),
        (office("other/file.bin"), None),
        (office("word/document.xml", ("word/vbaProject.bin",)), None),
        (b"text\x00with null", None),
        (b"\xff\xfe\xfa", None),
    ],
)
def test_detection_uses_content(tmp_path, content, expected):
    path = tmp_path / "upload"
    path.write_bytes(content)

    kind = detect_file_type(path)

    if expected is None:
        assert kind is None
    else:
        assert expected in kind.content_type


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("../../etc/passwd", "passwd"),
        ("C:\\temp\\notes.pdf", "notes.pdf"),
        ("a\r\nb\x00.pdf", "ab.pdf"),
        ("invoice\u202efdp.exe", "invoicefdp.exe"),
        ("..", "file"),
        ("ملخص.pdf", "ملخص.pdf"),
    ],
)
def test_names_are_cleaned(given, expected):
    assert clean_name(given) == expected


async def chunks(*parts):
    for part in parts:
        yield part


@pytest.mark.parametrize(
    "key", ["../secret", "/etc/passwd", "ab/../../x", "ab/" + "a" * 32 + "\n"]
)
async def test_storage_rejects_foreign_keys(tmp_path, key):
    storage = LocalFileStorage(tmp_path)

    with pytest.raises(StorageError):
        await storage.open(key)
    with pytest.raises(StorageError):
        await storage.delete(key)


async def test_stage_stops_at_limit_and_cleans_up(tmp_path):
    consumed = []

    async def endless():
        while True:
            consumed.append(1)
            yield b"x" * 10

    with pytest.raises(FileTooLarge):
        await LocalFileStorage(tmp_path).stage(endless(), 25)

    assert len(consumed) == 3
    assert list((tmp_path / "tmp").iterdir()) == []


async def test_interrupted_stream_leaves_no_temporary_file(tmp_path):
    async def broken():
        yield b"part"
        raise ConnectionError("client went away")

    with pytest.raises(ConnectionError):
        await LocalFileStorage(tmp_path).stage(broken(), 100)

    assert list((tmp_path / "tmp").iterdir()) == []


async def test_stage_reports_size_and_hash(tmp_path):
    staged = await LocalFileStorage(tmp_path).stage(chunks(b"ab", b"c"), 3)

    assert staged.size == 3
    assert staged.sha256.startswith("ba7816bf")


def test_jpeg_detection_does_not_read_entire_file(tmp_path, monkeypatch):
    path = tmp_path / "large.jpg"
    path.write_bytes(b"\xff\xd8\xff" + b"x" * (2 * 1024 * 1024) + b"\xff\xd9")

    def forbidden(*args, **kwargs):
        raise AssertionError("JPEG detection must stream the file")

    monkeypatch.setattr(type(path), "read_bytes", forbidden)

    assert detect_file_type(path).content_type == "image/jpeg"
