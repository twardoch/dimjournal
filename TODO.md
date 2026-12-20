# TODO List

## High Priority (Next 1-2 weeks)

### Error Handling

- [ ] Implement custom exception hierarchy
- [ ] Add retry logic with exponential backoff for network operations
- [ ] Improve error messages for better user experience

### Testing

- [ ] Restore comprehensive test coverage (target >80%)
- [ ] Add integration tests for main workflows
- [ ] Set up coverage reporting

## Medium Priority (Next month)

### Type Safety

- [x] Add type hints to all functions and methods
- [x] Configure mypy (via `pyproject.toml`)
- [ ] Add py.typed marker file
- [ ] Add mypy to CI and pre-commit hooks

### Configuration

- [ ] Implement configuration file support (YAML/TOML)
- [ ] Add environment variable support
- [ ] Make timeouts and retries configurable

### CLI Improvements

- [ ] Add subcommands (config, test-auth)
- [ ] Improve progress indicators and user feedback

### Deployment

- [ ] Document remote browser bridge requirements for containers
- [ ] Add docker-compose.yml
- [ ] Document Docker deployment process
- [ ] Add installation script for common platforms

## Low Priority (Future enhancements)

### Performance

- [ ] Implement parallel image downloads
- [ ] Optimize image processing pipeline
- [ ] Add caching layer

### Features

- [ ] Export metadata to CSV/SQLite formats
- [ ] Add web interface for browsing archives
- [ ] Implement search functionality
- [ ] Add batch operations support

### Documentation

- [ ] Generate API documentation with Sphinx
- [ ] Create architecture diagrams
- [ ] Write troubleshooting guide
- [ ] Record setup video tutorials

### Quality Assurance

- [ ] Set up continuous deployment
- [ ] Add performance benchmarks
- [ ] Implement automated browser testing
- [ ] Add security scanning

## Completed Tasks

- [x] 2026-07 modernization: migrated to `hatchling` + `hatch-vcs`, removed `setup.py`/`setup.cfg`/`tox.ini`
- [x] Added ruff + mypy config; `dimjournal.py` and `__init__.py` are lint/type clean
- [x] Fixed the broken PNG-metadata fallback (undefined `img_array`) and the `<pre>` payload guard
- [x] Added `.github/workflows/release.yml` (tag → build → GitHub release → PyPI Trusted Publishing)
- [x] Added `docs/assets/icon.png` and README Visual section
- [x] Update CHANGELOG.md with recent changes
- [x] Create comprehensive improvement plan (PLAN.md)
- [x] Create simplified TODO list (this file)
