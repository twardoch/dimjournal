# this_file: src/dimjournal/verify.py
"""Read dated archive PNGs and export the six embedded job fields."""

import re
import stat
import struct
import zlib
from collections.abc import Iterator
from io import BytesIO
from pathlib import Path

from PIL import Image

from .png import verified_png

_FIELDS = ("Title", "Author", "Description", "Copyright", "Creation Time", "Software")
_LEVELS = (r"[0-9]{4}", r"0[1-9]|1[0-2]", r"(?is).+\.png")


def _check_png(path: Path) -> dict:
    try:
        with Image.open(BytesIO(verified_png(path)), formats=["PNG"]) as image:
            image.load()
            fields = {key: image.info.get(key) for key in _FIELDS}
    except (
        OSError,
        ValueError,
        SyntaxError,
        struct.error,
        zlib.error,
        Image.DecompressionBombError,
    ):
        return {"status": "error", "error": "Invalid or unreadable PNG"}
    missing = [k for k, v in fields.items() if not isinstance(v, str) or not v.strip()]
    if missing:
        return {"status": "error", "error": "Missing metadata: " + ", ".join(missing)}
    return {"status": "ok", "metadata": fields}


def verify_archive(root: Path) -> Iterator[dict]:
    """Report each YYYY/MM PNG or traversal error without exposing the root path."""

    def scan(path: Path, depth: int) -> Iterator[dict]:
        name = path.relative_to(root).as_posix()
        try:
            mode = path.lstat().st_mode
            if stat.S_ISLNK(mode):
                yield {"file": name, "status": "error", "error": "Refusing archive symlink"}
            elif depth == len(_LEVELS) and stat.S_ISREG(mode):
                yield {"file": name, **_check_png(path)}
            elif depth < len(_LEVELS) and stat.S_ISDIR(mode):
                for child in sorted(path.iterdir()):
                    if re.fullmatch(_LEVELS[depth], child.name):
                        yield from scan(child, depth + 1)
            else:
                yield {"file": name, "status": "error", "error": "Unexpected archive entry type"}
        except OSError:
            yield {"file": name, "status": "error", "error": "Cannot read archive entry"}

    yield from scan(root, 0)
