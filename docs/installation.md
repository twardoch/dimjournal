---
this_file: docs/installation.md
---

# Installation

Install [uv](https://docs.astral.sh/uv/) and use Python 3.10 or later.

```bash
uv tool install dimjournal
dimj --help
dimj expand 'a {red,blue} kite'
```

Expect two prompts. Parsing and expansion use Midjargon locally. To try
the published version without installing it, use `uvx --from dimjournal dimj --help`.

## OpenCLI for jobs and original downloads

Install [OpenCLI and Browser Bridge](https://github.com/jackwener/opencli#readme)
in the browser profile where you use Midjourney. For the Vexy supplement,
use Node.js 20.18.1 or later and OpenCLI 2.1.x.

```bash
npm install -g @jackwener/opencli@2.1
opencli profile list
dimj mj --help
dimj whoami
```

If several profiles are connected, set `OPENCLI_PROFILE` to the signed-in
alias before running `dimj whoami`. Use `dimj login` to sign in interactively.
Confirm that `dimj history --limit 1` can read your account.

## Vexy for archives and liked styles

The public plugin checkout checked on 2026-12-20 only exposed invoice commands.
PNG archives and liked styles require an extended plugin revision. Ordinary
OpenCLI downloads and offline prompt tools work without it.

Install the [Vexy supplement](https://github.com/vexyart/vexy-opencli-plugins)
in the same OpenCLI installation. If you already manage the plugin locally,
check the command list before installing another copy.

```bash
opencli plugin install github:vexyart/vexy-opencli-plugins
opencli vexy-midjourney --help
```

The supplement must expose `job-metadata` for archives and both `liked-styles`
and `style-images` for styles. If the list only shows invoice commands, use
a revision containing the required adapters. The styles reader relies on
the English end marker on the Explore page. Check `dimj sref list --limit 1`
before a full download.

## Autojourney for generation and description

Connect the Autojourney local tools and extension, open Midjourney, then
run `dimj targets` and `dimj capabilities`. An empty target list means no
Midjourney tab is reporting to Autojourney. These checks do not submit jobs.

## Check the selected executable

Dimjournal checks `~/.bun/bin/opencli` and `~/.autojourney/bin/autojourney`
before PATH. If `opencli midjourney --help` and `dimj mj --help` differ, run
`type -a opencli`. Set `DIMJ_OPENCLI` to the absolute path of the executable
with the required commands. Set `DIMJ_AUTOJOURNEY` similarly for Autojourney.

## Development checkout

Run these commands at the root of the source tree.

```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e '.[test]'
python -m pytest
python -m dimjournal --help
```

For paired development with a sibling Midjargon checkout, add
`-e ../midjargon` to the install command. This lets you verify changes to
prompt parsing before they reach the published dependency.
