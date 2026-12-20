# this_file: src/dimjournal/archive.py
"""Archive original OpenCLI PNGs with job metadata from Vexy."""

from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from PIL import Image

from .png import embed_metadata, verified_png


def _fields(row: dict) -> dict[str, str]:
    author = row.get("username") or "Unknown"
    fields = {
        "Title": row.get("prompt") or row.get("full_command") or "",
        "Author": author,
        "Description": row.get("full_command") or row.get("prompt") or "",
        "Copyright": author,
        "Creation Time": row.get("enqueue_time", ""),
        "Software": "Midjourney via Dimjournal",
    }
    if not all(isinstance(value, str) and value for value in fields.values()):
        raise ValueError("Missing or invalid job metadata")
    return fields


def _complete(path: Path, fields: dict[str, str]) -> bool:
    if path.is_symlink():
        raise ValueError("Refusing to follow an archive symlink")
    if not path.exists():
        return False
    verified_png(path)
    with Image.open(path, formats=["PNG"]) as image:
        image.load()
        if any(image.info.get(key) != value for key, value in fields.items()):
            raise ValueError(f"Existing file has different metadata: {path}")
    return True


def _download(run: Callable, job: str, index: int, path: Path, fields: dict[str, str]) -> None:
    with TemporaryDirectory(dir=path.parent) as temp:
        (row,) = run(
            "midjourney",
            "download",
            job,
            "--kind",
            "image",
            "--index",
            str(index),
            "--output",
            temp,
        )
        if (
            row.get("job_id") != job
            or type(row.get("index")) is not int
            or row["index"] != index
            or row.get("mime") != "image/png"
            or not isinstance(row.get("file"), str)
        ):
            raise ValueError(
                "Expected the requested original PNG. Use dimj download for other formats."
            )
        source = Path(row["file"]).expanduser()
        if source.parent.resolve() != Path(temp).resolve() or source.is_symlink():
            raise ValueError("Unexpected OpenCLI download path")
        embed_metadata(source, fields)
        # Publish only a complete file and never overwrite a concurrent download.
        path.hardlink_to(source)


def archive_job(job: str, index: str, output: Path, run: Callable) -> list[dict]:
    """Save selected candidates by date without collecting account history."""
    job = str(UUID(job))
    (row,) = run("vexy-midjourney", "job-metadata", "--job", job)
    count = row.get("batch_size")
    if row.get("job_id") != job or type(count) is not int or not 1 <= count <= 4:
        raise ValueError("Invalid job metadata or unsupported batch size")
    fields = _fields(row)
    date = datetime.fromisoformat(fields["Creation Time"].replace("Z", "+00:00"))
    indices = range(1, count + 1) if index == "all" else [int(index)]
    folder = output.expanduser().resolve()
    for part in (date.strftime("%Y"), date.strftime("%m")):
        folder /= part
        if folder.is_symlink():
            raise ValueError("Refusing to follow a dated archive symlink")
    results = []
    for i in indices:
        if not 1 <= i <= count:
            raise ValueError(f"Candidate must be between 1 and {count}")
        path = folder / f"{date:%Y%m%d-%H%M}_{job}_{i}.png"
        exists = _complete(path, fields)
        if not exists:
            folder.mkdir(parents=True, exist_ok=True)
            _download(run, job, i, path, fields)
        results.append(
            {"index": i, "file": str(path), "status": "skipped" if exists else "archived"}
        )
    return results
