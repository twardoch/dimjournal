---
this_file: README.md
---

# Dimjournal

Use `dimj` to parse a prompt, submit it to Midjourney, inspect jobs and
archive [My Liked Styles](https://www.midjourney.com/explore?tab=styles_likes).
`dimjournal` and `python -m dimjournal` run the same CLI. The old
`--archive_folder` crawler and Python `download()` entry point have been removed.
Existing archives remain untouched.

## Install and check

Use Python 3.10 or later and [uv](https://docs.astral.sh/uv/).

```bash
uv tool install dimjournal
dimj --help
dimj parse 'a forest --sref 123 --ar 3:2'
dimj expand 'a {red,blue} kite'
```

The last two commands run offline. Expect a JSON object with a style
reference and a list of two prompts. Try the CLI without installing it
with `uvx --from dimjournal dimj --help`.

## Connect your browser

Install only the [backends](docs/installation.md) you need. Archives and
liked styles require an extended Vexy plugin. The public invoice-only
revision does not provide those commands.

| Task | Requirement | Check |
| --- | --- | --- |
| History, status and original downloads | OpenCLI with Browser Bridge and a signed-in Midjourney tab | `dimj mj --help` |
| PNG archives | OpenCLI and the Vexy `job-metadata` command | `opencli vexy-midjourney --help` |
| Liked styles | OpenCLI and the Vexy `liked-styles` and `style-images` commands | `dimj sref list --limit 1` |
| Generation, description and waiting | Autojourney and its browser extension | `dimj targets` |

If multiple OpenCLI profiles are connected, run `opencli profile list` and
set `OPENCLI_PROFILE` to the alias of the signed-in profile. The style reader
uses the English Explore interface. See [setup and troubleshooting](docs/installation.md)
for selecting an executable and checking the adapter version.

## Download originals and archive PNGs

Use the UUID from `dimj history`. The official OpenCLI adapter retrieves
the original through your signed-in browser.

```bash
dimj history --type image --status completed --limit 5
dimj download JOB_ID --index 1 --output ~/Pictures/originals
dimj archive JOB_ID --index 1 -o ~/Pictures/archive
dimj archive JOB_ID
dimj archive --recent 5 --index 1 -o ~/Pictures/archive
```

`download` keeps the original bytes and accepts native OpenCLI options.
`archive` saves all candidates by default, or one numbered from 1 to 4.
It writes PNGs in `~/Pictures/Midjourney/dimjournal/YYYY/MM` by UTC date.
Each filename includes the job UUID and candidate number. Reruns check the
image and metadata before skipping it. Conflicting files are left untouched.
Use `download` for video and non-PNG formats.

Archived PNGs contain the prompt, full command, creator name
(or Unknown), copyright, creation time and software name. Use an untouched
original and inspect its existing metadata before sharing.

Use either a job UUID or `--recent N` (1–100 completed image jobs).
Each run reads a fresh selection, so retry a specific failure by UUID.
Progress goes to standard error. The JSON array on standard output lists
files and any error for each job. A failed job makes the command exit nonzero.

## Check an archive offline

```bash
dimj verify ~/Pictures/archive > archive.jsonl
```

This reads `YYYY/MM/*.png` without changing files. Each line contains a
relative path, a status and either the six metadata fields or an error.
Keep the export private because it contains prompts and creator names.
An empty archive, damaged PNG, missing field or symlink in the dated layout
causes a nonzero exit. The check cannot identify absent candidates.

## Save liked styles

```bash
dimj sref list --limit 3
dimj sref download
dimj sref download --folders --limit 3 -o ~/Pictures/liked-styles
```

Omit the limit to fetch all styles. Files go to `~/Pictures/Midjourney/fav-styles`
unless you pass `-o`. Each style becomes `SREF.webp`, the grid sample, beside
`SREF.json`. The JSON holds the style ID, page URL, preview
URLs and the image filename. With `--folders`, each style gets its own directory
with four numbered previews and a `style.json` mapping source URLs to files.
Rerunning skips complete styles and repairs missing or damaged images. If you
converted a sample, for example to `SREF.jpg`, dimj keeps it and updates the JSON. Existing
files that dimj did not write are left untouched. A failed download returns
a nonzero exit status. Keep private archives outside the repository.

## Work with jobs

```bash
dimj history --limit 5
dimj status JOB_ID
dimj download --help
dimj quota
```

Generation and description use your signed-in account and can spend credits.
Pass one quoted prompt to submit one job. Expansion is a separate preview.
Use the Autojourney ID for `wait` and the Midjourney ID for `status`.

```bash
dimj generate 'a forest --ar 3:2' --idempotency-key forest-001
dimj wait AUTOJOURNEY_ID
dimj describe ./reference.jpg
```

Autojourney Downloader can save newly generated media when the extension
reports a connected downloader in `dimj targets`. Append
`--save-dir "$HOME/Pictures/Autojourney"` to a generation command and run
`dimj wait AUTOJOURNEY_ID --wait-download` to wait for the local files.
Check history after a timeout before submitting again.

## Develop and verify

From the repository root, create a development environment and run the offline suite.

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e '.[test]'
python -m pytest
python -m dimjournal --help
```

Use `./build.sh` for the package checks and distributions, and
`./build.sh --docs --strict` to validate the documentation. The test suite
uses fixtures. To verify signed-in access separately, run `dimj history --limit 1`
and check the [archive and style examples](docs/usage.md). Keep private
outputs outside the repository.

[PNG metadata API](docs/api.md) · [Changelog](CHANGELOG.md) · [Authors](AUTHORS.md) · [Apache 2.0 license](LICENSE.txt)
