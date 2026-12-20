---
this_file: docs/api.md
---

# PNG metadata API

`dimjournal.png.embed_metadata(path, fields)` replaces the supplied PNG text
keys in a regular file. It validates the result before replacing the file.
Use a working copy to retain the original. Other chunks, including compressed
image data, are preserved.

```python
from pathlib import Path
from shutil import copyfile

from dimjournal.png import embed_metadata

copy = copyfile(Path("original.png"), Path("archive.png"))
embed_metadata(copy, {"Title": "Night sky", "Author": "Example"})
```

The [archive command](usage.md) reads job metadata from Vexy and fills
Title, Author, Description, Copyright, Creation Time and Software.
The former browser client and crawler have been removed.
