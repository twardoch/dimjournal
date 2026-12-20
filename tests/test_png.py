# this_file: tests/test_png.py
"""Verify the archive writer against actual PNG files."""

from pathlib import Path
from unittest.mock import patch

import pytest
from PIL import Image, PngImagePlugin

from dimjournal.png import embed_metadata


@pytest.fixture
def original(tmp_path: Path) -> Path:
    path = tmp_path / "original.png"
    info = PngImagePlugin.PngInfo()
    info.add_text("Title", "old title", zip=True)
    info.add_itxt("Author", "old author")
    info.add_text("Description", "old prompt")
    info.add_text("Other", "untouched")
    info.add(b"vpAg", b"private data")
    Image.new("RGBA", (9, 7), (10, 20, 30, 40)).save(path, pnginfo=info, compress_level=0)
    return path


def test_embed_metadata_preserves_original_chunks(original: Path) -> None:
    fields = {
        "Title": "Łódź 🌲",
        "Author": "Artist",
        "Description": "雲 --ar 3:2",
        "Copyright": "© Artist",
        "Creation Time": "2026-12-20",
        "Software": "Dimjournal",
    }
    before = original.read_bytes()
    embed_metadata(original, fields)
    after = original.read_bytes()
    assert after.split(b"IDAT", 1)[1] == before.split(b"IDAT", 1)[1]
    assert b"vpAgprivate data" in after
    with Image.open(original) as image:
        image.load()
        assert image.getpixel((0, 0)) == (10, 20, 30, 40)
        assert image.text == {**fields, "Other": "untouched"}
    embed_metadata(original, fields)
    assert original.read_bytes() == after


@pytest.mark.parametrize("data", [b"", b"not png", None])
def test_embed_metadata_rejects_bad_downloads(original: Path, data: bytes | None) -> None:
    if data is None:
        data = original.read_bytes()[:-1]
    original.write_bytes(data)
    with pytest.raises((OSError, ValueError)):
        embed_metadata(original, {"Title": "test"})
    assert original.read_bytes() == data


def test_embed_metadata_preserves_original_on_failure(original: Path) -> None:
    before = original.read_bytes()
    with pytest.raises(ValueError):
        embed_metadata(original, {"Title": "bad\x00text"})
    with patch.object(Path, "replace", side_effect=PermissionError), pytest.raises(PermissionError):
        embed_metadata(original, {"Title": "text"})
    assert original.read_bytes() == before
    assert list(original.parent.iterdir()) == [original]


def test_rejects_appended_png(original: Path) -> None:
    data = original.read_bytes() * 2
    original.write_bytes(data)
    with pytest.raises(ValueError):
        embed_metadata(original, {"Title": "first"})
    assert original.read_bytes() == data
