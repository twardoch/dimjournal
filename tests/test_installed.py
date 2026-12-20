# this_file: tests/test_installed.py
"""Exercise the installed commands without an account or running browser."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

JOB = "12345678-1234-1234-1234-123456789abc"


def invoke(*args: str, root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(Path(sys.executable).with_name("dimj")), *args],
        cwd=root,
        text=True,
        capture_output=True,
        timeout=20,
        env={**os.environ, "DIMJ_OPENCLI": str(root / "opencli")},
    )


@pytest.mark.parametrize(
    "selection", [[], ["--recent", "0"], ["--recent", "101"], [JOB, "--recent", "1"]]
)
def test_archive_rejects_ambiguous_or_unbounded_selection(tmp_path, selection):
    assert invoke("archive", *selection, root=tmp_path).returncode == 2


def test_installed_parser_keeps_options_after_missing_weight(tmp_path):
    result = invoke("parse", "kite --sw --sref 001 --raw", root=tmp_path)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {
        "text": "kite",
        "images": [],
        "style_reference": ["001"],
        "raw": None,
    }


def test_installed_archive_and_offline_export(tmp_path):
    backend = tmp_path / "opencli"
    Image.new("RGB", (4, 3), "green").save(tmp_path / "fixture.png")
    backend.write_text("""#!/usr/bin/env python3
import json, shutil, sys
from pathlib import Path
site, command, *args = sys.argv[1:]
job = '12345678-1234-1234-1234-123456789abc'
if (site,command) == ('midjourney','history'):
    row = dict(job_id=job, type='image', status='completed')
elif (site,command) == ('vexy-midjourney','job-metadata'):
    row = dict(job_id=job, batch_size=1, prompt='forest', full_command='forest --raw',
               username='Example', enqueue_time='2026-03-01T10:00:00Z')
else:
    assert (site,command) == ('midjourney','download')
    file = Path(args[args.index('--output')+1]) / 'original.png'
    shutil.copyfile('fixture.png',file)
    row = dict(job_id=job, index=1, file=str(file), mime='image/png')
print(json.dumps(dict(ok=True,data=[row])))
""")
    backend.chmod(0o700)
    args = ("archive", "--recent", "1", "-o", "archive")
    first = invoke(*args, root=tmp_path)
    assert first.returncode == 0, first.stderr
    assert json.loads(first.stdout)[0]["files"][0]["status"] == "archived"
    (tmp_path / "fixture.png").unlink()
    second = invoke(*args, root=tmp_path)
    assert second.returncode == 0, second.stderr
    assert json.loads(second.stdout)[0]["files"][0]["status"] == "skipped"
    backend.unlink()
    checked = invoke("verify", "archive", root=tmp_path)
    assert checked.returncode == 0, checked.stderr
    record = json.loads(checked.stdout)
    assert record["metadata"]["Title"] == "forest"
    (tmp_path / "archive" / record["file"]).write_bytes(b"damaged")
    bad = invoke("verify", "archive", root=tmp_path)
    assert bad.returncode == 1 and json.loads(bad.stdout)["status"] == "error"


def test_verify_empty_archive(tmp_path):
    result = invoke("verify", ".", root=tmp_path)
    assert result.returncode == 1 and not result.stdout
    assert "No PNG" in result.stderr
