# Contributing to ShockwaveTR

Thanks for wanting to help. Bug reports, ideas and pull requests are all welcome.

## Before you start

- Use the issue forms: they ask for the output of `shockwavetr doctor`, which solves most "it doesn't work for me" reports.
- ShockwaveTR works with **public information** and is meant for learning, administration and legitimate analysis.
  Changes aimed at targeting private individuals will not be accepted.
- Everything user-facing (menus, messages, documentation) is in **English**.

## Set up

```bash
git clone https://github.com/patpuralu/ShockwaveTrack.git
cd ShockwaveTrack

python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m pip install ruff
```

## Check your work

```bash
python -m unittest discover -s tests -t . -v
ruff check .
```

The tests run offline. Network calls are mocked, so please do the same in new tests.
Two documentation tests keep the README honest: every file it references must exist, and every command,
flag, environment variable and theme must be documented there and in `.env.example`.

## Where things live

| Folder | What it holds |
|---|---|
| `shockwavetr/modules/` | The lookups. Each one returns plain data and knows nothing about the screen. |
| `shockwavetr/ui/` | The menu, the Rich renderers, themes and the key reader. |
| `shockwavetr/core/` | HTTP client, validation, target detection, history, reports, preferences. |
| `shockwavetr/runner.py` | Runs any lookup by kind. Shared by the menu and the command line. |
| `tests/` | One test file per area. |

## Adding a platform to Username Search

Edit `PLATFORMS` in `shockwavetr/modules/username_search.py`. How a site is checked decides how it is reported:

| `check` | Use it when |
|---|---|
| `status` | A missing profile gives a real **404**. |
| `marker` | Everything is 200, but a missing profile contains a known text (set `marker`). |
| `manual` | The site can't be told apart (login wall, single-page app, bot protection). |

Before adding a platform, try **one username that exists and one that does not**, and check what each returns.
Set `pattern` if the platform restricts which usernames are valid. Never mark a site `status` or `marker` unless you
have seen the difference with your own eyes: a wrong "found" is worse than "check manually".

## Adding a module

1. Write the lookup in `shockwavetr/modules/`, returning a dictionary.
2. Register it in `shockwavetr/runner.py`.
3. Add a renderer in `shockwavetr/ui/render.py` and a screen in `shockwavetr/ui/menu.py`.
4. Add a sub-command in `shockwavetr/cli.py`.
5. Document it in the README, and add tests for each layer.

## Pull requests

- Keep each pull request focused on one thing.
- Fill in the checklist in the template.
- For visual changes, attach a screenshot.
- Never include API keys, personal data or information about real people in code, tests or screenshots.

By contributing you agree that your work is released under the project's [MIT License](LICENSE).
