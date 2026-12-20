---
this_file: WORK.md
---

# Issue 101 verification

The `dimj` entry point uses Midjargon for offline prompts, Autojourney for
submission and waiting, OpenCLI for job operations and the Vexy adapter for
liked styles and job metadata. Both CLI names now run the same code.

## Original PNG archive

- Removed Selenium, the Chrome driver, cookie storage, legacy authentication
  and crawling. A clean wheel installation confirmed that neither driver
  package nor the retired Python module was importable.
- OpenCLI downloaded an original PNG. The Vexy supplement returned the
  metadata missing from the built-in status command. All four archived
  candidates reopened with the six expected fields. For candidate one,
  the 896 × 1344 pixels and compressed IDAT bytes matched the untouched
  original. Repeating the operation skipped all four.
- The installed wheel repeated a live one-candidate archive with matching
  pixels and six fields. AutoJourney Downloader 0.0.56 was connected to
  the extension. No new generation was submitted.
- 47 Dimjournal tests and 540 plugin tests passed. Regression cases cover
  truncated PNGs and prompts beginning with “Imagine”. Independent review
  approved both corrections. Ruff passed for changed Python files, mypy
  passed on the package, and strict MkDocs passed. The repository-wide
  Ruff check reports four pre-existing issues in scripts/test.py and
  scripts/release.py.

## Historical backup probe before removal

The one-page test used a new archive and a separate Chrome profile. The
system Python 3.13 launcher failed to import Dimjournal. The checkout's
Python 3.12 launcher opened Chrome. Manual login reached an authenticated
`/explore` page, but the command waited for `/app/` and wrote no files.

- `/app/` returned 404. The account page lacked the expected `__NEXT_DATA__`.
- Both variants of `/api/app/recent-jobs/` returned 401 on plain requests
  and 404 with the current site's request headers. In the same session
  `/api/imagine` returned 200 with a job inside a data envelope.
- Given a current job's original image URL separately, the legacy downloader
  saved a real PNG. Reopening confirmed the dimensions and a test title.
  A local fixture also verified deduplication, dated paths, six PNG text
  fields and skipping an archived record on rerun.
- All 22 legacy tests passed. They do not prove live backup compatibility.

## Earlier checks before removal

- Python 3.12 passed all 56 Dimjournal tests. Ruff passed for source and
  tests. Formatting, mypy on the package and strict MkDocs passed. The
  repository-wide Ruff check also reports nine existing findings in scripts.
- Built the sdist and wheel. Installed both local project wheels into an
  isolated environment. Repeated style references survived parsing next to
  `--raw`. The legacy command displayed help.
- Use the paired Midjargon checkout until its fixes are released. Its suite
  passed 94 tests with the same five pre-existing failures in test_core.py.

## Live read-only checks

- Autojourney reported a connected Midjourney tab. OpenCLI returned one
  recent job through `dimj history --limit 1`.
- The signed-in English Explore feed returned 367 unique styles and 1,468
  preview URLs. Direct CDN requests failed with HTTP 403. The Vexy adapter
  retrieved previews from within the signed-in browser.
- Downloaded two styles. The installed wheel skipped both and added a third.
  Reopened all 12 WebP images and checked each manifest against the listing.
  A subsequent run skipped all three. No full account archive was requested.
- No paid submission, release or publication was performed. Recheck the
  Explore feed and English footer if the site changes.
