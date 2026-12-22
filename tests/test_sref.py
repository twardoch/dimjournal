# this_file: tests/test_sref.py
"""Offline checks for liked-style archives."""

import base64
import json
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest
from PIL import Image

from dimjournal.sref import download_styles

URL = "https://cdn.midjourney.com/example.png"
STYLE = {"sref": "123", "images": [URL + "?secret=private"], "cookie": "private"}


def _preview(fmt: str = "PNG") -> bytes:
    data = BytesIO()
    Image.new("RGB", (4, 4)).save(data, format=fmt)
    return data.getvalue()


@pytest.fixture
def fetch() -> Mock:
    return Mock(return_value={**STYLE, "image_data": [base64.b64encode(_preview()).decode()]})


def test_download_styles_when_empty_then_no_writes(tmp_path: Path, fetch: Mock) -> None:
    assert download_styles([], tmp_path, fetch) == {
        "downloaded": 0,
        "skipped": 0,
        "failed": 0,
        "errors": [],
    }
    assert not list(tmp_path.iterdir())


def test_download_styles_when_repeated_then_preserves_pairs(tmp_path: Path, fetch: Mock) -> None:
    assert download_styles([STYLE], tmp_path, fetch)["downloaded"] == 1
    metadata = tmp_path / "123/style.json"
    assert "private" not in metadata.read_text()
    record = json.loads(metadata.read_text())
    assert record["sref"] == "123"
    assert record["images"] == [URL]
    image = tmp_path / "123/01.png"
    assert record["files"] == [image.name]
    with Image.open(image) as saved:
        saved.verify()
    stamp = metadata.stat().st_mtime_ns
    assert download_styles([STYLE], tmp_path, fetch)["skipped"] == 1
    assert metadata.stat().st_mtime_ns == stamp
    fetch.assert_called_once_with("123")
    image.unlink()
    assert download_styles([STYLE], tmp_path, fetch)["downloaded"] == 1
    assert image.is_file()
    image.write_bytes(b"truncated")
    assert download_styles([STYLE], tmp_path, fetch)["downloaded"] == 1
    assert image.read_bytes() == _preview()


def test_download_styles_when_interrupted_then_no_partial_pair(tmp_path: Path, fetch: Mock) -> None:
    style = {"sref": "456", "images": [URL, URL + ".other"]}
    fetch.side_effect = [TimeoutError("private"), fetch.return_value]
    result = download_styles([style, STYLE], tmp_path, fetch)
    assert result["failed"] == result["downloaded"] == 1
    assert "456" in result["errors"][0] and "private" not in str(result)
    assert not (tmp_path / "456").exists()
    fetch.side_effect = None
    fetch.return_value = {**style, "image_data": fetch.return_value["image_data"] * 2}
    assert download_styles([style], tmp_path, fetch)["downloaded"] == 1
    assert (tmp_path / "456/02.png").is_file()


@pytest.mark.parametrize(
    "payload",
    [
        {"sref": "456"},
        {"images": [URL]},
        {"image_data": []},
        {"image_data": ["invalid!"]},
        {"image_data": [base64.b64encode(b"<html>Sign in").decode()]},
        {"image_data": [None]},
    ],
)
def test_download_styles_when_response_invalid_then_fail(
    tmp_path: Path, fetch: Mock, payload: dict
) -> None:
    fetch.return_value.update(payload)
    result = download_styles([STYLE], tmp_path, fetch)
    assert result["failed"] == 1
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "bad",
    [
        {"sref": "../oops"},
        {"images": []},
        {"images": ["https://cdn.midjourney.com@evil.example/a"]},
    ],
)
def test_download_styles_when_untrusted_then_reject(tmp_path: Path, fetch: Mock, bad: dict) -> None:
    with pytest.raises(ValueError):
        download_styles([STYLE | bad], tmp_path, fetch)
    fetch.assert_not_called()


def test_download_styles_when_folder_occupied_then_preserve_files(
    tmp_path: Path, fetch: Mock
) -> None:
    folder = tmp_path / "123"
    folder.mkdir()
    existing = folder / "01.png"
    existing.write_bytes(b"personal")
    assert download_styles([STYLE], tmp_path, fetch)["failed"] == 1
    assert existing.read_bytes() == b"personal"
    fetch.assert_not_called()


def test_download_styles_when_webp_then_preserve_original(tmp_path: Path, fetch: Mock) -> None:
    data = _preview("WEBP")
    fetch.return_value["image_data"] = [base64.b64encode(data).decode()]
    assert download_styles([STYLE], tmp_path, fetch)["downloaded"] == 1
    assert (tmp_path / "123/01.webp").read_bytes() == data


@pytest.mark.parametrize("filename", ["garbage", "02.webp", "02.png"])
def test_repair_rejects_unowned_files_before_replacing_any(
    tmp_path: Path, fetch: Mock, filename: str
) -> None:
    style = {"sref": "123", "images": [URL, URL + ".other"]}
    fetch.return_value = {**style, "image_data": fetch.return_value["image_data"] * 2}
    folder = tmp_path / "123"
    folder.mkdir()
    manifest = json.dumps({**style, "files": ["01.png", filename]})
    (folder / "style.json").write_text(manifest)
    personal = folder / "02.png"
    if filename == "02.png":
        personal.symlink_to(tmp_path / "missing")
    else:
        personal.write_bytes(b"personal")
    assert download_styles([style], tmp_path, fetch)["failed"] == 1
    assert not (folder / "01.png").exists()
    assert (folder / "style.json").read_text() == manifest
    if filename == "02.png":
        assert personal.is_symlink()
    else:
        assert personal.read_bytes() == b"personal"


def test_download_styles_when_backend_missing_then_abort(tmp_path: Path, fetch: Mock) -> None:
    fetch.side_effect = RuntimeError("unavailable")
    with pytest.raises(RuntimeError, match="unavailable"):
        download_styles([STYLE, STYLE], tmp_path, fetch)
    fetch.assert_called_once_with("123")


def test_download_styles_when_batch_then_report_progress(
    tmp_path: Path, fetch: Mock, capsys: pytest.CaptureFixture[str]
) -> None:
    download_styles([STYLE, STYLE], tmp_path, fetch)
    log = capsys.readouterr()
    assert not log.out
    assert log.err.splitlines() == ["1/2 downloaded", "2/2 skipped"]


def test_missing_preview_preserves_later_styles(tmp_path: Path, fetch: Mock) -> None:
    first = STYLE | {"sref": "456"}
    fetch.side_effect = [first | {"image_data": []}, fetch.return_value]
    result = download_styles([first, STYLE], tmp_path, fetch)
    assert result["failed"] == result["downloaded"] == 1
    assert not (tmp_path / "456").exists()
    assert (tmp_path / "123/style.json").exists()


def test_flat_when_repeated_then_sample_and_metadata_named_by_sref(
    tmp_path: Path, fetch: Mock
) -> None:
    style = STYLE | {"images": [URL, URL + ".other"]}
    fetch.return_value = {
        **style,
        "image_data": [base64.b64encode(_preview("WEBP")).decode(), "unused"],
    }
    assert download_styles([style], tmp_path, fetch, flat=True)["downloaded"] == 1
    assert sorted(p.name for p in tmp_path.iterdir()) == ["123.json", "123.webp"]
    record = json.loads((tmp_path / "123.json").read_text())
    assert record == {"sref": "123", "images": [URL, URL + ".other"], "file": "123.webp"}
    assert (tmp_path / "123.webp").read_bytes() == _preview("WEBP")
    stamp = (tmp_path / "123.json").stat().st_mtime_ns
    assert download_styles([style], tmp_path, fetch, flat=True)["skipped"] == 1
    assert (tmp_path / "123.json").stat().st_mtime_ns == stamp
    (tmp_path / "123.webp").write_bytes(b"truncated")
    assert download_styles([style], tmp_path, fetch, flat=True)["downloaded"] == 1
    assert (tmp_path / "123.webp").read_bytes() == _preview("WEBP")
    assert (tmp_path / "123.json").stat().st_mtime_ns == stamp
    assert fetch.call_count == 2


def test_flat_when_response_invalid_then_no_partial_pair(tmp_path: Path, fetch: Mock) -> None:
    fetch.return_value["image_data"] = [base64.b64encode(b"<html>Sign in").decode()]
    assert download_styles([STYLE], tmp_path, fetch, flat=True)["failed"] == 1
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("existing", ["123.png", "123.jpg", "123.json"])
def test_flat_when_files_unowned_then_preserve(tmp_path: Path, fetch: Mock, existing: str) -> None:
    personal = tmp_path / existing
    personal.write_text('{"sref": "999"}' if existing.endswith("json") else "personal")
    before = personal.read_bytes()
    assert download_styles([STYLE], tmp_path, fetch, flat=True)["failed"] == 1
    assert personal.read_bytes() == before
    assert sorted(p.name for p in tmp_path.iterdir()) == [existing]
    fetch.assert_not_called()


def test_flat_when_repair_format_differs_then_keep_metadata(tmp_path: Path, fetch: Mock) -> None:
    manifest = json.dumps({"sref": "123", "images": [URL], "file": "123.webp"})
    (tmp_path / "123.json").write_text(manifest)
    assert download_styles([STYLE], tmp_path, fetch, flat=True)["failed"] == 1
    assert not (tmp_path / "123.png").exists()
    assert (tmp_path / "123.json").read_text() == manifest


def test_flat_when_image_symlink_then_fail(tmp_path: Path, fetch: Mock) -> None:
    (tmp_path / "123.json").write_text(
        json.dumps({"sref": "123", "images": [URL], "file": "123.png"})
    )
    (tmp_path / "123.png").symlink_to(tmp_path / "missing")
    assert download_styles([STYLE], tmp_path, fetch, flat=True)["failed"] == 1
    assert (tmp_path / "123.png").is_symlink()
    fetch.assert_not_called()


def test_flat_when_sample_converted_then_adopt_without_download(
    tmp_path: Path, fetch: Mock
) -> None:
    (tmp_path / "123.json").write_text(
        json.dumps({"sref": "123", "images": [URL], "file": "123.webp"})
    )
    (tmp_path / "123.jpg").write_bytes(_preview("JPEG"))
    for _ in range(2):
        assert download_styles([STYLE], tmp_path, fetch, flat=True)["skipped"] == 1
    assert json.loads((tmp_path / "123.json").read_text())["file"] == "123.jpg"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["123.jpg", "123.json"]
    fetch.assert_not_called()
