---
this_file: docs/installation.md
---

# Installation

Use Python 3.10 or later. These steps install the development version.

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
