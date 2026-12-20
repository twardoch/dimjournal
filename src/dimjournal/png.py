# this_file: src/dimjournal/png.py
"""Embed archive metadata without recompressing Midjourney originals."""

from collections.abc import Iterator
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, PngImagePlugin


def _chunks(source: bytes, fields: dict[str, str]) -> Iterator[tuple[bytes, bytes]]:
    """Copy verified PNG chunks except for the text entries being replaced."""
    pos = 8
    while pos < len(source):
        length = int.from_bytes(source[pos : pos + 4], "big")
        kind = source[pos + 4 : pos + 8]
        end = pos + 12 + length
        chunk = source[pos:end]
        pos = end
        if kind in (b"tEXt", b"zTXt", b"iTXt"):
            key = chunk[8:-4].split(b"\0", 1)[0].decode("latin-1")
            if key in fields:
                continue
        yield kind, chunk


def verified_png(path: Path) -> bytes:
    """Check chunk integrity, including the end marker Pillow skips."""
    data = path.read_bytes()
    if not data.endswith(b"\x00\x00\x00\x00IEND\xaeB\x60\x82"):
        raise ValueError(f"Invalid PNG end marker in {path}")
    try:
        stream = BytesIO(data)
        with Image.open(stream, formats=["PNG"]) as image:
            image.verify()
            # Pillow stops at the first IEND header, before its four-byte CRC.
            if stream.tell() + 4 != len(data):
                raise ValueError("Unexpected data following PNG end marker")
    except SyntaxError as exc:
        raise ValueError("Invalid PNG checksum") from exc
    return data


def embed_metadata(path: Path, fields: dict[str, str]) -> None:
    """Replace matching PNG text entries and preserve all other chunks verbatim."""
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular PNG file")
    info = PngImagePlugin.PngInfo()
    for key, value in fields.items():
        if not 1 <= len(key) <= 79 or "\0" in key or "\0" in value:
            raise ValueError("Invalid PNG text field")
        info.add_text(key, value)

    source = verified_png(path)
    with TemporaryDirectory(dir=path.parent) as temp:
        staged = Path(temp) / "image.png"
        with staged.open("wb") as output:
            output.write(source[:8])
            for kind, chunk in _chunks(source, fields):
                output.write(chunk)
                if kind == b"IHDR":
                    for tag, data, *_ in info.chunks:
                        PngImagePlugin.putchunk(output, tag, data)

        with Image.open(staged, formats=["PNG"]) as image:
            image.load()
            if any(image.info.get(key) != value for key, value in fields.items()):
                raise ValueError("PNG metadata verification failed")
        staged.replace(path)
