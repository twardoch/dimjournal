# this_file: tests/test_cli.py
"""Exercise dimj without submitting jobs."""

import json
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

import pytest

from dimjournal.cli import command_parser, fetch_style, main


def test_parse_and_expand(capsys):
    assert main(["parse", "forest --sref 123"]) == 0
    assert json.loads(capsys.readouterr().out)["style_reference"] == ["123"]
    assert main(["expand", "{red,blue} sky"]) == 0
    assert json.loads(capsys.readouterr().out) == ["red sky", "blue sky"]


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (
            ["generate", "a; b --ar 3:2"],
            ["send", "--platform", "midjourney", "--type", "generate", "--prompt", "a; b --ar 3:2"],
        ),
        (
            ["describe", "a b.jpg"],
            ["send", "--platform", "midjourney", "--type", "describe", "--ref", "a b.jpg"],
        ),
        (["history", "--limit", "3"], ["midjourney", "history", "--limit", "3"]),
        (["invoices"], ["vexy-midjourney", "invoices"]),
        (["wait", "a,b"], ["wait", "--job-ids", "a,b"]),
    ],
)
def test_route(args, expected):
    with patch("dimjournal.cli.subprocess.run", return_value=CompletedProcess([], 7)) as run:
        assert main(args) == 7
        assert run.call_args.args[0][1:] == expected
        run.assert_called_once()


def test_sref_download(tmp_path):
    rows = [{"sref": "123", "images": ["https://cdn.midjourney.com/a.png"]}]
    with (
        patch(
            "dimjournal.cli.subprocess.run",
            return_value=CompletedProcess([], 0, json.dumps({"ok": True, "data": rows})),
        ) as run,
        patch("dimjournal.sref.download_styles", return_value={"failed": 1}) as save,
    ):
        assert main(["sref", "download", "--limit", "1", "-o", str(tmp_path), "--folders"]) == 1
        assert run.call_args.args[0][1:] == [
            "vexy-midjourney",
            "liked-styles",
            "--limit",
            "1",
            "-f",
            "json",
        ]
        save.assert_called_once_with(rows, tmp_path, fetch_style, flat=False)


def test_sref_download_when_no_output_then_fav_styles_folder():
    args = command_parser().parse_args(["sref", "download"])
    assert args.output.expanduser() == Path.home() / "Pictures/Midjourney/fav-styles"
    assert args.folders is False


@pytest.mark.parametrize("data", ["bad", '{"error":"login"}'])
def test_sref_invalid_response(data):
    with patch("dimjournal.cli.subprocess.run", return_value=CompletedProcess([], 0, data)):
        assert main(["sref", "list"]) == 1


def test_negative_limit():
    with pytest.raises(SystemExit) as exc:
        main(["sref", "list", "--limit", "-1"])
    assert exc.value.code == 2


def test_nonfinite_parameter_is_invalid(capsys):
    assert main(["parse", "cat --sref 123 --sw NaN"]) == 1
    assert not capsys.readouterr().out


def test_sref_list_empty(capsys):
    with patch(
        "dimjournal.cli.subprocess.run",
        return_value=CompletedProcess([], 0, '{"ok":true,"data":[]}'),
    ):
        assert main(["sref", "list"]) == 0
    assert json.loads(capsys.readouterr().out) == []


def test_fetch_style():
    row = {
        "sref": "123",
        "images": ["https://cdn.midjourney.com/preview.webp"],
        "image_data": ["test"],
    }
    with patch(
        "dimjournal.cli.subprocess.run",
        return_value=CompletedProcess([], 0, json.dumps({"ok": True, "data": [row]})),
    ) as run:
        assert fetch_style("123") == row
        assert run.call_args.args[0][1:] == [
            "vexy-midjourney",
            "style-images",
            "--sref",
            "123",
            "-f",
            "json",
        ]


def test_backend_error(capsys):
    with patch("dimjournal.cli.subprocess.run", return_value=CompletedProcess([], 1, "")):
        assert main(["sref", "list"]) == 1
    assert "liked-styles" in capsys.readouterr().err


def test_sref_list_only_outputs_public_metadata(capsys):
    row = {
        "sref": "123",
        "images": ["https://cdn.midjourney.com/s.webp?token=private"],
        "cookie": "private",
        "url": "https://www.midjourney.com/styles/0_123?token=private",
    }
    with patch(
        "dimjournal.cli.subprocess.run", return_value=CompletedProcess([], 0, json.dumps([row]))
    ):
        assert main(["sref", "list"]) == 0
    assert json.loads(capsys.readouterr().out) == [
        {
            "sref": "123",
            "images": ["https://cdn.midjourney.com/s.webp"],
            "url": "https://www.midjourney.com/styles/0_123",
        }
    ]


@pytest.mark.parametrize(
    "row",
    [
        {"sref": "123", "images": []},
        {
            "sref": "123",
            "images": ["https://cdn.midjourney.com/s.webp"],
            "name": {"cookie": "private"},
        },
        {
            "sref": "123",
            "images": ["https://cdn.midjourney.com/s.webp"],
            "url": "https://user:pass@www.midjourney.com/styles/0_123",
        },
        {"sref": "abc", "images": ["https://cdn.midjourney.com/image.png"]},
    ],
)
def test_sref_list_rejects_bad_styles(row, capsys):
    with patch(
        "dimjournal.cli.subprocess.run", return_value=CompletedProcess([], 0, json.dumps([row]))
    ):
        assert main(["sref", "list"]) == 1
    assert not capsys.readouterr().out
