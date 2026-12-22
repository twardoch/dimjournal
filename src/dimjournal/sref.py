# this_file: src/dimjournal/sref.py
"""Archive the liked styles returned by OpenCLI's vexy-midjourney adapter."""

import base64
import json
import re
import sys
from collections.abc import Callable
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from PIL import Image

Fetch = Callable[[str], dict]
_CDN = "cdn.midjourney.com"
_MAX_BYTES = 32 * 1024 * 1024
_SAMPLE_TYPES = ("png", "jpg", "jpeg", "webp")
_EXTENSIONS = "(png|jpe?g|webp)"


def style_metadata(style: dict) -> dict:
    """Return the public fields shared by the style listing and archive."""
    if not isinstance(style, dict) or not re.fullmatch(r"[0-9]+", str(style.get("sref"))):
        raise ValueError("Expected a numeric sref")
    images = style.get("images")
    if not isinstance(images, list) or not images:
        raise ValueError(f"Missing preview images for sref {style['sref']}")
    record = {key: style[key] for key in ("sref", "style_id", "name", "url") if key in style}
    for field in ("style_id", "name", "url"):
        if field in record and not isinstance(record[field], str):
            raise ValueError(f"Expected a string for {field}")
    if "url" in record:
        page = urlsplit(record["url"])
        if page.scheme != "https" or page.netloc != "www.midjourney.com":
            raise ValueError("Expected a Midjourney style URL")
        record["url"] = page._replace(query="", fragment="").geturl()
    record["images"] = []
    for url in images:
        parts = urlsplit(url) if isinstance(url, str) else None
        if not parts or parts.scheme != "https" or parts.netloc != _CDN or not parts.path:
            raise ValueError("Expected HTTPS Midjourney CDN image URLs")
        record["images"].append(parts._replace(query="", fragment="").geturl())
    return record


def _previews(style: dict, fetch: Fetch) -> list[str]:
    result = fetch(str(style["sref"]))
    if (
        not isinstance(result, dict)
        or result.get("sref") != style["sref"]
        or result.get("images") != style["images"]
    ):
        raise ValueError("Preview response does not match the listed style")
    images = result.get("image_data")
    if (
        not isinstance(images, list)
        or len(images) != len(style["images"])
        or not all(isinstance(item, str) for item in images)
    ):
        raise ValueError("Missing style image data")
    return images


def _save(encoded: str, folder: Path, stem: str) -> str:
    if len(encoded) > 4 * ((_MAX_BYTES + 2) // 3):
        raise ValueError("Preview too large")
    data = base64.b64decode(encoded, validate=True)
    if len(data) > _MAX_BYTES:
        raise OSError("Preview too large")
    with Image.open(BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as image:
        image.load()
        extension = str(image.format).lower()
        filename = f"{stem}.{extension}"
    (folder / filename).write_bytes(data)
    return filename


def _intact(path: Path) -> bool:
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("Unsafe image destination")
    try:
        with Image.open(path, formats=["PNG", "JPEG", "WEBP"]) as image:
            image.load()
    except (OSError, ValueError):
        return False
    return True


def _repairs(folder: Path, files: list) -> list[int]:
    repairs = []
    for index, name in enumerate(files, 1):
        if not isinstance(name, str) or not re.fullmatch(rf"{index:02d}\.(png|jpeg|webp)", name):
            raise ValueError("Invalid archive filename")
        if not _intact(folder / name):
            repairs.append(index)
    return repairs


def _archive(style: dict, record: dict, output: Path, fetch: Fetch) -> str:
    folder = output / str(record["sref"])
    metadata = folder / "style.json"
    if folder.is_symlink() or metadata.is_symlink():
        raise OSError("Unsafe archive path")
    if folder.exists() and not metadata.exists() and any(folder.iterdir()):
        raise OSError("Unrecognized style directory")
    files: list[str] = []
    repairs = list(range(1, len(style["images"]) + 1))
    if metadata.exists():
        saved = json.loads(metadata.read_text(encoding="utf-8"))
        files = saved.pop("files", []) if isinstance(saved, dict) else []
        if saved != record or not isinstance(files, list) or len(files) != len(record["images"]):
            raise OSError("Conflicting style metadata")
        repairs = _repairs(folder, files)
        if not repairs:
            return "skipped"
    previews = _previews(style, fetch)
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temp:
        stage = Path(temp)
        names = [_save(previews[i - 1], stage, f"{i:02d}") for i in repairs]
        if files:
            if names != [files[i - 1] for i in repairs] or any(
                (folder / name).is_symlink() for name in names
            ):
                raise ValueError("Repair would replace an unowned image")
            for name in names:
                (stage / name).replace(folder / name)
        else:
            record["files"] = names
            (stage / "style.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            stage.rename(folder)
    return "downloaded"


def _sample(style: dict, record: dict, output: Path, fetch: Fetch) -> str:
    """Save the first preview as SREF.EXT beside SREF.json, writing the JSON last."""
    sref = record["sref"]
    metadata = output / f"{sref}.json"
    if metadata.is_symlink() or (metadata.exists() and not metadata.is_file()):
        raise OSError("Unsafe metadata path")
    name = None
    if metadata.exists():
        saved = json.loads(metadata.read_text(encoding="utf-8"))
        name = saved.pop("file", None) if isinstance(saved, dict) else None
        if saved != record or not re.fullmatch(rf"{sref}\.{_EXTENSIONS}", str(name)):
            raise OSError("Conflicting style metadata")
        if _intact(output / str(name)):
            return "skipped"
        if converted := _converted(output, sref, str(name)):
            _write_json(metadata, record | {"file": converted})
            return "skipped"
    elif any((output / f"{sref}.{ext}").exists() for ext in _SAMPLE_TYPES):
        raise OSError("Unrecognized style image")
    sample = _previews(style, fetch)[0]
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temp:
        stage = Path(temp)
        saved_name = _save(sample, stage, sref)
        if name not in (None, saved_name) or (output / saved_name).is_symlink():
            raise ValueError("Repair would replace an unowned image")
        (stage / saved_name).replace(output / saved_name)
        if name is None:
            _write_json(metadata, record | {"file": saved_name})
    return "downloaded"


def _converted(output: Path, sref: str, recorded: str) -> str | None:
    """Return an intact SREF image in another format, e.g. a JPEG converted from the WebP."""
    for ext in _SAMPLE_TYPES:
        if f"{sref}.{ext}" != recorded and _intact(output / f"{sref}.{ext}"):
            return f"{sref}.{ext}"
    return None


def _write_json(path: Path, record: dict) -> None:
    with TemporaryDirectory(dir=path.parent) as temp:
        staged = Path(temp) / path.name
        staged.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        staged.replace(path)


def download_styles(
    styles: list[dict], output: str | Path, fetch: Fetch, *, flat: bool = False
) -> dict:
    """Save each style separately, retaining completed styles after network failures.

    The default layout is SREF/NN.EXT plus SREF/style.json with every preview.
    With flat=True each style becomes SREF.EXT (the first, grid preview) and SREF.json.
    """
    if not isinstance(styles, list):
        raise ValueError("Expected a list of liked styles")
    records = [style_metadata(style) for style in styles]
    summary: dict = {"downloaded": 0, "skipped": 0, "failed": 0, "errors": []}
    destination = Path(output).expanduser()
    for index, (style, record) in enumerate(zip(styles, records, strict=True), 1):
        try:
            outcome = (_sample if flat else _archive)(style, record, destination, fetch)
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            outcome = "failed"
            summary["errors"].append(f"sref {record['sref']}: {type(exc).__name__}")
        summary[outcome] += 1
        if len(styles) > 1:
            print(f"{index}/{len(styles)} {outcome}", file=sys.stderr)
    return summary
