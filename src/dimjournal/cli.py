# this_file: src/dimjournal/cli.py
"""Command-line orchestration for Midjourney."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

MJ = {"action", "download", "history", "login", "quota", "settings", "status", "whoami"}
VEXY = {"invoices", "invoice-pdf"}
AJ = {"targets", "capabilities", "open"}


def executable(name: str) -> str:
    """Prefer Bun's adapter-capable CLI over the older desktop shim."""
    local = Path.home() / (
        ".bun/bin/opencli" if name == "opencli" else ".autojourney/bin/autojourney"
    )
    return os.environ.get(f"DIMJ_{name.upper()}") or (str(local) if local.is_file() else name)


def opencli_rows(site: str, command: str, *options: str) -> list[dict]:
    cmd = [executable("opencli"), site, command, *options, "-f", "json"]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, text=True, timeout=120)
    if result.returncode:
        raise RuntimeError(f"Check the {site} {command} command and the signed-in OpenCLI profile.")
    rows = json.loads(result.stdout)
    if isinstance(rows, dict) and rows.get("ok") is True:
        rows = rows.get("data")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError(f"Invalid rows from {site} {command}")
    return rows


def style_rows(command: str, *options: str) -> list[dict]:
    rows = opencli_rows("vexy-midjourney", command, *options)
    if not all(row.get("sref") and isinstance(row.get("images"), list) for row in rows):
        raise ValueError(f"Expected styles with sref and images from {command}")
    return rows


def fetch_style(sref: str) -> dict:
    (row,) = style_rows("style-images", "--sref", sref)
    return row


def liked_styles(args: argparse.Namespace) -> int:
    from .sref import download_styles, style_metadata

    rows = style_rows("liked-styles", "--limit", str(args.limit))
    if args.operation == "list":
        print(json.dumps([style_metadata(row) for row in rows], indent=2, ensure_ascii=False))
        return 0
    summary = download_styles(rows, args.output.expanduser(), fetch_style, flat=not args.folders)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return int(bool(summary["failed"]))


def command_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dimj",
        description="Midjourney prompts, generation, jobs and liked styles.",
        epilog="OpenCLI commands accept native options. Use dimj history --help or dimj mj --help.",
    )
    commands = parser.add_subparsers(
        dest="command", required=True, title="commands", metavar="COMMAND"
    )
    for name in ("parse", "expand"):
        commands.add_parser(name, help=f"{name} a prompt with Midjargon").add_argument("prompt")
    archive = commands.add_parser("archive", help="save original PNGs with embedded job metadata")
    selection = archive.add_mutually_exclusive_group(required=True)
    selection.add_argument("job", nargs="?", help="Midjourney job UUID")
    selection.add_argument(
        "--recent", type=int, metavar="N", help="last N completed image jobs (1-100)"
    )
    verify = commands.add_parser(
        "verify", help="check an archive offline and print metadata as JSON Lines"
    )
    verify.add_argument("root", type=Path, help="directory containing YYYY/MM folders")
    archive.add_argument("--index", default="all", choices=("1", "2", "3", "4", "all"))
    archive.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("~/Pictures/Midjourney/dimjournal"),
        help="archive root (default: %(default)s)",
    )
    styles = commands.add_parser("sref", help="list or download My Liked Styles")
    operations = styles.add_subparsers(dest="operation", required=True)
    for name in ("list", "download"):
        op = operations.add_parser(name)
        op.add_argument("--limit", type=int, default=0, help="number of styles (default: all)")
        if name == "download":
            op.add_argument(
                "-o",
                "--output",
                type=Path,
                default=Path("~/Pictures/Midjourney/fav-styles"),
                help="destination (default: %(default)s)",
            )
            op.add_argument(
                "--folders",
                action="store_true",
                help="save SREF/ folders with all four previews instead of SREF.webp and SREF.json",
            )

    for name, argument in (("generate", "prompt"), ("describe", "image"), ("wait", "job_ids")):
        aj = commands.add_parser(
            name,
            help={
                "generate": "submit a prompt via Autojourney",
                "describe": "describe a local image via Autojourney",
                "wait": "wait for Autojourney job IDs",
            }[name],
            description="Additional Autojourney options follow the argument.",
        )
        aj.add_argument(argument)
        aj.add_argument("options", nargs=argparse.REMAINDER)
    for name, description in {
        "targets": "show connected Autojourney tabs",
        "capabilities": "show supported generation and reference types",
        "open": "open Midjourney in the browser",
        "history": "list recent Midjourney jobs",
        "status": "inspect a Midjourney job by ID",
        "download": "save a job's original media",
        "action": "vary, upscale, animate or cancel a job",
        "login": "sign in to Midjourney",
        "whoami": "check the signed-in account",
        "quota": "check remaining generation time",
        "settings": "read current creation settings",
        "invoices": "list invoices through Vexy",
        "invoice-pdf": "save an invoice through Vexy",
        "mj": "run a native OpenCLI Midjourney command",
    }.items():
        commands.add_parser(name, help=description)

    return parser


def verify_files(root: Path) -> int:
    from .verify import verify_archive

    failed = False
    found = False
    for record in verify_archive(root.expanduser()):
        found = True
        print(json.dumps(record, ensure_ascii=False))
        failed |= record["status"] != "ok"
    if not found:
        raise ValueError("No PNG files found in dated archive folders")
    return int(failed)


def dispatch(argv: list[str]) -> int:
    if argv and argv[0] in MJ | VEXY | {"mj"}:
        site = "vexy-midjourney" if argv[0] in VEXY else "midjourney"
        native = argv[1:] if argv[0] == "mj" else argv
        return subprocess.run([executable("opencli"), site, *native], timeout=1800).returncode
    if argv and argv[0] in AJ:
        return subprocess.run(
            [executable("autojourney"), argv[0], "--platform", "midjourney", *argv[1:]], timeout=120
        ).returncode

    parser = command_parser()
    args = parser.parse_args(argv)
    if args.command == "verify":
        return verify_files(args.root)
    if args.command == "archive":
        from .archive import archive_job

        if args.recent is not None:
            if not 1 <= args.recent <= 100:
                parser.error("--recent must be between 1 and 100")
            from .archive import archive_recent

            rows = archive_recent(args.recent, args.index, args.output, opencli_rows)
            print(json.dumps(rows, indent=2))
            return int(any("error" in row for row in rows))

        print(json.dumps(archive_job(args.job, args.index, args.output, opencli_rows), indent=2))
        return 0
    if args.command == "sref":
        if args.limit < 0:
            parser.error("--limit must be nonnegative")
        return liked_styles(args)
    if args.command in {"parse", "expand"}:
        from midjargon import expand_midjargon_input, parse_midjargon_prompt_to_dict

        fn = expand_midjargon_input if args.command == "expand" else parse_midjargon_prompt_to_dict
        print(json.dumps(fn(args.prompt), indent=2, ensure_ascii=False, allow_nan=False))
        return 0
    if args.command == "wait":
        params = ["wait", "--job-ids", args.job_ids]
    else:
        params = ["send", "--platform", "midjourney", "--type", args.command]
        params += ["--prompt", args.prompt] if args.command == "generate" else ["--ref", args.image]
    return subprocess.run(
        [executable("autojourney"), *params, *args.options], timeout=1800
    ).returncode


def main(argv: list[str] | None = None) -> int:
    try:
        return dispatch(sys.argv[1:] if argv is None else argv)
    except subprocess.TimeoutExpired:
        print("dimj: backend timed out. Check job history before retrying.", file=sys.stderr)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"dimj: {error}", file=sys.stderr)
    return 1
