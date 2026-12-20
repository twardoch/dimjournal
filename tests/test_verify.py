# this_file: tests/test_verify.py
"""Read-only checks on a real dated archive."""

from pathlib import Path
from unittest.mock import patch

import pytest
from PIL import Image

from dimjournal.png import embed_metadata
from dimjournal.verify import verify_archive

FIELDS = {
    "Title": "虹",
    "Author": "Alex",
    "Description": "虹 --ar 3:2",
    "Copyright": "Alex",
    "Creation Time": "2026-01-03T01:02:03.000Z",
    "Software": "Midjourney via Dimjournal",
}


@pytest.fixture
def png(tmp_path: Path) -> Path:
    path = tmp_path / "2026/01/image.png"
    path.parent.mkdir(parents=True)
    Image.new("RGB", (6, 4), "blue").save(path)
    return path


def test_verify_exports_only_archive_fields_without_writes(tmp_path: Path, png: Path) -> None:
    embed_metadata(png, {**FIELDS, "Other": "private"})
    stamp = png.stat().st_mtime_ns
    data = png.read_bytes()
    (tmp_path / "unrelated.png").write_bytes(b"ignore")
    assert list(verify_archive(tmp_path)) == [
        {"file": "2026/01/image.png", "status": "ok", "metadata": FIELDS}
    ]
    assert png.read_bytes() == data and png.stat().st_mtime_ns == stamp


def test_verify_continues_after_corrupt_and_incomplete_files(tmp_path: Path, png: Path) -> None:
    embed_metadata(png, FIELDS)
    png.with_name("bad.png").write_bytes(png.read_bytes()[:-4])
    other = png.with_name("missing.PNG")
    Image.new("RGB", (3, 4)).save(other)
    embed_metadata(other, {**FIELDS, "Title": " "})
    rows = list(verify_archive(tmp_path))
    assert [row["status"] for row in rows] == ["error", "ok", "error"]
    assert "Title" in rows[-1]["error"]
    assert str(tmp_path) not in str(rows)


@pytest.mark.parametrize("name", ["2026", "2026/01", "2026/01/image.png"])
def test_verify_does_not_follow_links(tmp_path: Path, png: Path, name: str) -> None:
    path = tmp_path / name
    target = tmp_path / "private"
    path.rename(target)
    path.symlink_to(target, target_is_directory=target.is_dir())
    (row,) = verify_archive(tmp_path)
    assert row["file"] == name and row["status"] == "error"
    assert "private" not in str(row)


def test_empty_missing_and_unreadable_roots(tmp_path: Path) -> None:
    assert not list(verify_archive(tmp_path))
    (missing,) = verify_archive(tmp_path / "missing")
    assert missing["status"] == "error"
    link = tmp_path / "link"
    link.symlink_to(tmp_path, target_is_directory=True)
    (linked,) = verify_archive(link)
    assert linked["status"] == "error"
    with patch.object(Path, "iterdir", side_effect=PermissionError("private")):
        (unreadable,) = verify_archive(tmp_path)
    assert unreadable["status"] == "error" and "private" not in str(unreadable)


def test_verify_rejects_directory_named_like_png(tmp_path: Path) -> None:
    (tmp_path / "2026/01/image.png").mkdir(parents=True)
    (row,) = verify_archive(tmp_path)
    assert row["status"] == "error"
    assert row["file"] == "2026/01/image.png"
