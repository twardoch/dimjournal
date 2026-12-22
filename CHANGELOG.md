# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.2.1] - 2026-12-22

- `dimj sref download` keeps a style sample you converted to another format, such
  as `SREF.jpg`, points `SREF.json` at it and skips the download, instead of
  fetching the WebP again beside it.

## [1.2.0] - 2026-12-22

- `dimj sref download` now saves one grid sample per liked style as
  `SREF.webp` with a `SREF.json` metadata file, in `~/Pictures/Midjourney/fav-styles`
  by default. It skips complete pairs, repairs damaged images and preserves files
  it did not write. Pass `--folders` for the previous four-preview `SREF/`
  folders, and `-o liked-styles` for the previous destination.

## [1.1.0] - 2026-12-20

- Archive up to 100 recent completed image jobs with `dimj archive --recent N`.
  Report progress and partial failures while keeping completed files.
- Check dated archives offline with `dimj verify ROOT` and export embedded
  job metadata as JSON Lines.
- Require Midjargon 2.3.0 for prompt parsing and expansion fixes. Run mypy
  and installed CLI tests against offline adapter fixtures in CI.

## [1.0.16] - 2026-12-20

- Validate liked-style listings and strip private URL parameters before
  printing metadata. Reject incorrect candidate indices and malformed PNGs.
- Consolidated setup and troubleshooting in the README and installation guide.
  Removed the old parallel build and release scripts.
- Require Midjargon 2.2.6 for repeated style references. Test on Python
  3.10 through 3.12 with the same build command locally and in CI.

## [1.0.15] - 2026-12-20

### Added

- `dimj` connects Midjargon, Autojourney, OpenCLI and the Vexy Midjourney plugin.
  Both console commands now invoke the same CLI.
- `dimj sref list` and `dimj sref download` read My Liked Styles, save four
  browser-fetched previews per style and resume from local metadata.
- `dimj archive` combines native original downloads and Vexy job metadata.
  It preserves compressed PNG data, embeds six text fields and skips verified
  files. `dimj download` continues to provide unchanged originals.
- Removed the Selenium driver, login and account scraping, job crawler,
  cookie persistence and old `download()` API. Use `dimj history` and
  `dimj archive JOB_ID` in place of the old automatic backup command.

- Live checks covered four archived candidates with six PNG fields each,
  identical compressed image data for the first candidate and repeat runs
  that skipped completed images. Three liked styles yielded 12 WebP previews.

## Earlier maintenance

- **CI workflow:** `.github/workflows/ci.yml` with ruff lint, ruff format-check, pytest, and build jobs using `uv` and `hatchling`.
- **Release workflow:** `.github/workflows/release.yml` triggered on `v*` tags — builds distributions, creates a GitHub release, and publishes to PyPI via Trusted Publishing (OIDC).
- **MkDocs site:** `mkdocs.yml` with Material theme; `docs/` containing `index.md`, `installation.md`, `usage.md`, `api.md`.
- **Project icon:** `docs/assets/icon.png`, referenced from the README.
- **`MidjourneyDownloader.generate_image_path()`:** Extracted image-path construction from `download_missing()` into a dedicated, testable method.
- **`MidjourneyDownloader.read_jobs()`:** Now handles missing `jobs_upscale.json` gracefully (returns `[]` instead of raising `FileNotFoundError`).

### Changed

- **Build system:** Migrated from `setuptools` + `setuptools_scm` to `hatchling` + `hatch-vcs`; removed the legacy `setup.py`, `setup.cfg`, and `tox.ini`.
- **Type hints & lint:** `dimjournal.py` and `__init__.py` are now `ruff` and `mypy` clean; added return/variable annotations and explanatory comments (e.g. why `undetected_chromedriver` is required).
- **`pyproject.toml`:** Added `[tool.ruff]`, `[tool.ruff.lint]`, `[tool.ruff.format]`, `[tool.mypy]`, and `[tool.hatch.*]` sections; removed `[tool.black]` and `[tool.isort]`; dropped `--cov-fail-under` from default pytest run.
- **`MidjourneyAPI.__init__()`:** `cookies_path` is now initialised in `__init__` so `save_cookies()` works even when `log_in()` is mocked in tests.
- **`MidjourneyJobCrawler.load_archive_data()`:** Now returns `self.archive_data` for easier testing.
- **`download_missing()`:** Refactored to call `generate_image_path()`; fixed an invalid `except dt.datetime.strptime` clause (replaced with `except ValueError`).

### Fixed

- **PNG metadata fallback:** `fetch_and_write_image()` referenced an undefined `img_array` in a broken, unreachable `except` block. Rewritten so a `pymtpng` failure cleanly falls back to writing the raw image bytes.
- **`request_recent_jobs()`:** Guard against a missing `<pre>` payload (no longer raises `AttributeError` on `None`), and repaired the JSON-decode error-log snippet.
- **Test: leap-year date subtraction** — corrected expected result for `2024-03-01 − 90 days` (is `2023-12-02`, not `2023-12-01`).
- **Test: `test_load_archive_data_*`** — aligned JSON file format with actual flat-list storage and updated assertions.
- **Test: `test_update_archive_data`** — set `crawler.archive_data` to a list instead of a `{"jobs": [...]}` dict.
- **Test: `test_crawl_with_limit`** — added required `enqueue_time` field to mock job data.
- **Test: `test_download_missing_images`** — corrected filename (`jobs_upscale.json`) and data format (flat list).
- **Test: `test_download_function_success`** — updated `assert_called_once_with` to use keyword arguments matching the `download()` call site.

## [1.0.9] - 2025-06-25

### Added

- Created `PLAN.md` to outline project tasks and strategy.
- Created `TODO.md` to track pending tasks.
- Created `CHANGELOG.md` (this file) to document project changes.
- **Error Handling & Logging:** Significantly improved error handling across `dimjournal.py` with more specific exceptions, detailed logging messages (including `exc_info=True` for exceptions), and checks for common failure points (e.g., missing elements, network issues, file I/O problems).
- **README Enhancements:**
  - Added a "Features" section.
  - Included a "Disclaimer" regarding Midjourney's ToS.
  - Added prerequisites to the "Installation" section.
  - Updated CLI examples.
  - Provided a more detailed Python usage example including logging.
  - Added a "Contributing" section with guidelines.
- **Build & CI/CD:**
  - Updated GitHub Actions workflow (`.github/workflows/ci.yml`) to use newer versions of `actions/checkout` (v4) and `actions/setup-python` (v5).
  - Added a linting step with `flake8` to the CI workflow.
  - Ensured Python 3.10+ consistency for version-dependent imports (`importlib.metadata`).
- **Testing:**
  - Added a comprehensive test suite in `tests/test_dimjournal.py`.
  - Implemented tests for utility functions (`get_date_ninety_days_prior`).
  - Added mocked tests for `MidjourneyAPI` (login, user info fetching, job requests).
  - Added mocked tests for `MidjourneyJobCrawler` (archive loading, data updates, crawl logic).
  - Added mocked tests for `MidjourneyDownloader` (job reading, folder creation, image fetching/writing, download loop).
  - Used `pytest-mock` and `tmp_path` fixtures for effective testing.

### Changed

- **Code Refinements in `dimjournal.py`:**
  - Improved robustness of login sequence, user info parsing, and API request handling.
  - Enhanced file operations (reading/writing JSON, creating folders) with better error catching.
  - Made image downloading logic more resilient, including fallback for PNG metadata processing.
  - Refined logging messages to be more informative.
- **`src/dimjournal/__init__.py`:** Simplified `importlib.metadata` import for Python 3.10+ and set `dist_name` explicitly to `dimjournal`.
- Default archive path in `download()` function now uses a base `midjourney` folder under user's Pictures, then `dimjournal` (e.g., `~/Pictures/midjourney/dimjournal`).
