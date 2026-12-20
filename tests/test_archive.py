# this_file: tests/test_archive.py
"""Verify the two OpenCLI command contracts and the resulting files."""

import json
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired
from unittest.mock import patch

import pytest
from PIL import Image

from dimjournal.archive import archive_recent
from dimjournal.cli import main

JOB = "12345678-1234-1234-1234-123456789abc"
META = dict(
    job_id=JOB,
    prompt="虹",
    full_command="虹 --ar 3:2",
    username="Alex",
    enqueue_time="2026-01-03T01:02:03.000Z",
    batch_size=2,
)


def backend(cmd, **kwargs):
    if cmd[1:3] == ["vexy-midjourney", "job-metadata"]:
        assert cmd[cmd.index("--job") + 1] == JOB
        row = META
    else:
        assert cmd[1:4] == ["midjourney", "download", JOB]
        index = int(cmd[cmd.index("--index") + 1])
        file = Path(cmd[cmd.index("--output") + 1]) / "first.png"
        Image.new("RGB", (6, 4), "blue").save(file)
        row = dict(job_id=JOB, index=index, file=str(file), mime="image/png")
    return CompletedProcess(cmd, 0, json.dumps({"ok": True, "data": [row]}))


def test_archive_download_and_skip(tmp_path, capsys):
    args = ["archive", JOB, "--index", "all", "-o", str(tmp_path)]
    with patch("dimjournal.cli.subprocess.run", side_effect=backend) as run:
        assert main(args) == 0
        paths = sorted((tmp_path / "2026/01").glob("*.png"))
        assert len(paths) == 2
        with Image.open(paths[0]) as image:
            assert image.getpixel((0, 0)) == (0, 0, 255)
            assert image.info["Title"] == "虹"
            assert image.info["Description"] == META["full_command"]
            assert image.info["Author"] == image.info["Copyright"] == "Alex"
            assert image.info["Creation Time"] == META["enqueue_time"]
            assert image.info["Software"] == "Midjourney via Dimjournal"
        capsys.readouterr()
        run.reset_mock()
        assert main(args) == 0
        assert run.call_count == 1
        assert all(r["status"] == "skipped" for r in json.loads(capsys.readouterr().out))
        paths[0].write_bytes(b"owner file")
        assert main(args) == 1
        assert paths[0].read_bytes() == b"owner file"


@pytest.mark.parametrize(
    "change",
    [
        {"job_id": "wrong"},
        {"mime": "image/jpeg"},
        {"index": 2},
        {"index": True},
        {"index": 1.0},
        {"file": "/unrelated.png"},
    ],
)
def test_reject_mismatched_download(tmp_path, change):
    def bad(cmd, **kwargs):
        result = backend(cmd, **kwargs)
        if cmd[2] == "download":
            data = json.loads(result.stdout)
            data["data"][0].update(change)
            result.stdout = json.dumps(data)
        return result

    with patch("dimjournal.cli.subprocess.run", side_effect=bad):
        assert main(["archive", JOB, "--index", "1", "-o", str(tmp_path)]) == 1
    assert not list(tmp_path.rglob("*.png"))


def test_truncated_archive_is_not_skipped_or_overwritten(tmp_path):
    args = ["archive", JOB, "--index", "1", "-o", str(tmp_path)]
    with patch("dimjournal.cli.subprocess.run", side_effect=backend):
        assert main(args) == 0
        path = next(tmp_path.rglob("*.png"))
        damaged = path.read_bytes()[:-12]
        path.write_bytes(damaged)
        assert main(args) == 1
        assert path.read_bytes() == damaged


def test_recent_preserves_partial_job_and_resumes(tmp_path: Path, capsys) -> None:
    other = "12345678-1234-1234-1234-123456789def"
    jobs = [JOB, other]
    downloads = []

    def run(site: str, cmd: str, *args: str) -> list[dict]:
        if cmd == "history":
            assert site == "midjourney"
            assert args == ("--limit", "2", "--type", "image", "--status", "completed")
            return [{"job_id": job, "type": "image", "status": "completed"} for job in jobs]
        if cmd == "job-metadata":
            return [META | {"job_id": args[-1]}]
        job = args[0]
        index = int(args[args.index("--index") + 1])
        downloads.append((job, index))
        if len(downloads) == 2:
            raise TimeoutExpired(cmd, 120)
        path = Path(args[-1]) / "candidate.png"
        Image.new("RGB", (4, 4)).save(path)
        return [{"job_id": job, "index": index, "file": str(path), "mime": "image/png"}]

    first, second = archive_recent(2, "all", tmp_path, run)
    assert first["job_id"] == JOB and first["error"] and len(first["files"]) == 1
    assert second["job_id"] == other and "error" not in second and len(second["files"]) == 2
    assert downloads == [(job, i) for job in jobs for i in (1, 2)]
    progress = capsys.readouterr().err
    assert "1/2" in progress and "2/2" in progress
    resumed = archive_recent(2, "all", tmp_path, run)
    assert len(downloads) == 5 and downloads[-1] == (JOB, 2)
    assert [f["status"] for job in resumed for f in job["files"]] == [
        "skipped",
        "archived",
        "skipped",
        "skipped",
    ]


@pytest.mark.parametrize("limit", [0, -1, 101, True, 1.0])
def test_recent_rejects_bad_limit_before_backend(tmp_path: Path, limit) -> None:
    with pytest.raises(ValueError):
        archive_recent(limit, "all", tmp_path, lambda *_: pytest.fail("unexpected call"))


@pytest.mark.parametrize(
    "bad", [{"type": "video"}, {"status": "running"}, {"job_id": "invalid"}, {"job_id": None}, {}]
)
def test_recent_preflights_entire_history(tmp_path: Path, bad: dict) -> None:
    row = {"job_id": JOB, "type": "image", "status": "completed"}

    def run(site: str, cmd: str, *args: str) -> list[dict]:
        assert cmd == "history"
        return [row, row | bad]

    with pytest.raises(ValueError):
        archive_recent(2, "all", tmp_path, run)
    assert not list(tmp_path.iterdir())


def test_recent_rejects_excess_history(tmp_path: Path) -> None:
    row = {"job_id": JOB, "type": "image", "status": "completed"}
    with pytest.raises(ValueError):
        archive_recent(1, "all", tmp_path, lambda *_: [row, row | {"job_id": "0" * 32}])
    assert archive_recent(100, "all", tmp_path, lambda *_: []) == []
