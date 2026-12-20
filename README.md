---
this_file: README.md
---

# Dimjournal

Use `dimj` to parse a prompt, submit it to Midjourney, inspect jobs and
archive [My Liked Styles](https://www.midjourney.com/explore?tab=styles_likes).
`dimjournal` and `python -m dimjournal` run the same CLI. The old
`--archive_folder` crawler and Python `download()` entry point have been removed.
Existing archives remain untouched.

## Install from source

From the Dimjournal checkout with Midjargon next to it, run

```bash
uv venv --python 3.12
uv pip install -e . -e ../midjargon
source .venv/bin/activate
dimj --help
dimj parse 'a forest --sref 123 --ar 3:2'
dimj expand 'a {red,blue} kite'
```

The local Midjargon checkout includes fixes for repeated style references
that are absent from 2.2.5. Parsing and expansion work offline.
For browser commands install the corresponding backend and sign in.

- **Autojourney** provides generation, description and waiting. Check
  `dimj targets` and `dimj capabilities` with its browser extension running.
- **OpenCLI** provides history, actions, downloads and account commands.
  Check `dimj mj --help` for the built-in Midjourney adapter. If multiple
  browser profiles are connected, set `OPENCLI_PROFILE` to the alias of
  the signed-in profile. Use the English Explore interface for liked styles.
- **Vexy** supplements OpenCLI. Install a revision of
  [vexy-opencli-plugins](https://github.com/vexyart/vexy-opencli-plugins)
  that lists `job-metadata`, `liked-styles` and `style-images` in
  `opencli vexy-midjourney --help`. The invoice-only release lacks these commands.

Dimj checks `~/.autojourney/bin/autojourney` and `~/.bun/bin/opencli`
before PATH. Set `DIMJ_AUTOJOURNEY` or `DIMJ_OPENCLI` to override either
executable.

## Download originals and archive PNGs

Use the UUID from `dimj history`. The official OpenCLI adapter retrieves
the original through your signed-in browser.

```bash
dimj history --type image --status completed --limit 5
dimj download JOB_ID --index 1 --output ~/Pictures/originals
dimj archive JOB_ID --index 1 -o ~/Pictures/archive
dimj archive JOB_ID
```

`download` keeps the original bytes and accepts native OpenCLI options.
`archive` saves all candidates by default, or one numbered from 1 to 4.
It writes PNGs in `~/Pictures/Midjourney/dimjournal/YYYY/MM` by UTC date.
Each filename includes the job UUID and candidate number. Reruns check the
image and metadata before skipping it. Conflicting files are left untouched.
Use `download` for video and non-PNG formats.

**Privacy:** Archived PNGs contain the prompt, full command, creator name
(or Unknown), copyright, creation time and software name. Use an untouched
original and inspect its existing metadata before sharing.

## Save liked styles

```bash
dimj sref list --limit 3
dimj sref download --limit 3 -o ~/Pictures/liked-styles
dimj sref download -o ~/Pictures/liked-styles
```

Omit the limit to fetch all styles. Each style gets its own directory with
numbered previews and a `style.json` mapping source URLs to files. Rerunning
skips complete styles and repairs missing images. A failed download returns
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

AutoJourney Downloader can save newly generated media when the extension
reports a connected downloader in `dimj targets`. Append
`--save-dir "$HOME/Pictures/Autojourney"` to a generation command and run
`dimj wait AUTOJOURNEY_ID --wait-download` to wait for the local files.
Check history after a timeout before submitting again.

### Contributing

1. Fork the repo and create a branch.
1. Install dev dependencies: `uv pip install -e ".[dev]"`
1. Lint: `ruff check src tests` · Format: `ruff format src tests`
1. Test: `pytest`
1. Open a pull request with a clear description.

Code style: Python 3.10+, ruff-enforced, type hints required, `logging` for diagnostics.

### Changelog

See [CHANGELOG.md](./CHANGELOG.md).

### License

Apache 2.0 — see [LICENSE.txt](./LICENSE.txt).

### Authors

See [AUTHORS.md](./AUTHORS.md).
