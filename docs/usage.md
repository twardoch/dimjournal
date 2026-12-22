---
this_file: docs/usage.md
---

# Usage

[Install Dimjournal and the browser adapters](installation.md) first.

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
