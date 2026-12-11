<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.svg">
  <img src="docs/logo-light.svg" alt="ShockwaveTR" width="560">
</picture>

<h3>Open source intelligence toolkit for the terminal</h3>

<p>
Look up IPs, domains, phone numbers, usernames and names from one clean interface,<br>
or script it with JSON output and exportable reports.
</p>

[![CI](https://github.com/patpuralu/ShockwaveTrack/actions/workflows/ci.yml/badge.svg)](https://github.com/patpuralu/ShockwaveTrack/actions)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-a855f7?style=flat-square)](LICENSE)
[![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS%20%7C%20Termux-4cc9f0?style=flat-square)](#installation)
[![Lint: ruff](https://img.shields.io/badge/lint-ruff-261230?style=flat-square)](https://github.com/astral-sh/ruff)
[![Version 2.0](https://img.shields.io/badge/version-2.0-f72585?style=flat-square)](#)

<p>
<a href="#highlights">Highlights</a> ·
<a href="#modules">Modules</a> ·
<a href="#installation">Installation</a> ·
<a href="#usage">Usage</a> ·
<a href="#command-line">Command line</a> ·
<a href="#configuration">Configuration</a> ·
<a href="#privacy">Privacy</a> ·
<a href="#development">Development</a>
</p>

<img src="docs/screenshots/menu.svg" alt="ShockwaveTR main menu" width="760">

</div>

---

## Highlights

- **One clean interface.** Press a number and the screen is replaced by the new page. No ENTER for menu choices, and scrolling up never shows old pages.
- **Smart search.** Paste an IP, domain, URL, email, phone, `@username` or a name and the right lookup runs.
- **Honest results.** Every username result says how reliable it is; a login wall is never reported as "found".
- **Scriptable.** `--json`, `--output`, stable exit codes, and a `doctor` command for CI or support.
- **Accessible.** Colour-blind safe themes and a no-colour mode. Status always has an icon and a label, never colour alone.
- **No API keys required.** Everything works out of the box. WHOIS is an optional extra.
- **Tested.** An offline test suite covers every module, the menu, and the key reader on a real pseudo-terminal.

---

## Modules

| # | Module | What you get |
|---|---|---|
| 1 | **Smart search** | Detects the type of whatever you paste and runs the right lookup |
| 2 | **IP Lookup** | Location, network, time zone, local time and reverse DNS |
| 3 | **Domain Lookup** | DNS, hosting, TLS certificate, SPF / DMARC and WHOIS |
| 4 | **Phone Analysis** | Validity, type, region, carrier, time zones and formats |
| 5 | **Username Search** | 22 platforms in parallel, with a live progress bar |
| 6 | **Name Search** | Exact-match search links, openable from the terminal |
| 7 | **Network Info** | Public IP, interfaces, subnets and default gateway |
| 8 | **History · Settings · Diagnostics** | Reopen past searches, tune the interface, check your setup |

### 1. Smart search
Paste anything and the right lookup runs: an IP, a domain or URL, an email, a phone number, an `@username` or a
full name. Force a type with a prefix when the guess is wrong: `domain:john.smith`, `user:jdoe`, `name:Alice`,
`ip:1.1.1.1`, `phone:612345678`.

### 2. IP Lookup
Geolocates any public IP and extracts all available information (press ENTER to look up your own):

- Country, city, region and postal code
- Coordinates + direct Google Maps link
- ISP, ASN and organization
- Timezone, real-time local time and UTC offset
- Reverse DNS (PTR)
- Calling code, capital, flag emoji and bordering countries

<div align="center">
<img src="docs/screenshots/ip.svg" alt="IP lookup" width="760">
</div>

> [!NOTE]
> IP geolocation is approximate (city level at best). It does not identify a person or an address.

### 3. Domain Lookup
Gets full information about a domain or URL:

- DNS resolution → IPv4 / IPv6
- Country, city and ISP of the server
- TLS certificate: issuer, expiry date, trust, protocol and names
- SPF and DMARC policy
- Registrar and creation date (via whoisxmlapi, optional)
- DNS records: A, AAAA, MX, NS, TXT, CNAME and SOA

<div align="center">
<img src="docs/screenshots/domain.svg" alt="Domain lookup" width="760">
</div>

### 4. Phone Analysis
Analyzes a phone number in international format (or with a region code):

- Location and region code
- Carrier
- Number timezone
- Formats: international, E.164, national, mobile dialing
- Real number validity (not just format check)
- Type: Mobile, Landline, VoIP, Toll-free, Premium rate

It runs offline. Location and carrier describe the number range, not the person or the device.

### 5. Username Search
Searches a username across **22 platforms in parallel**, with a live progress bar:

| Platform | Platform | Platform |
|---|---|---|
| GitHub | Instagram | TikTok |
| YouTube | Twitch | SoundCloud |
| Pinterest | Tumblr | Reddit |
| Twitter / X | LinkedIn | Behance |
| Medium | Flickr | Dribbble |
| DeviantArt | Steam | Spotify |
| Product Hunt | Quora | Telegram |
| Snapchat | | |

Supports searching **1 user or multiple at once** (comma-separated). Saves history with the results of each search.

Many sites answer "200 OK" for profiles that do not exist (login walls, single-page apps, bot protection), so each
result says how reliable it is:

| Status | Meaning |
|---|---|
| ✔ FOUND | The platform answered "200 OK" and is configured as one that returns a real 404 for missing profiles. |
| ↗ CHECK MANUALLY | The site can't be verified automatically. Open the URL yourself. |
| ? UNKNOWN | The request was blocked, timed out, or was redirected somewhere else. |
| – SKIPPED | The username isn't valid on that platform (for example `_` in a Tumblr name). |
| ✖ NOT FOUND | The platform answered 404. All of them are listed together on one line. |

<div align="center">
<img src="docs/screenshots/username.svg" alt="Username search" width="760">
</div>

> [!IMPORTANT]
> A match is a lead, never proof of identity.

### 6. Name Search
Builds exact-match search links for a full name (Google, Bing, DuckDuckGo) and social-platform searches. Press `o`
to open any of them from the terminal.

### 7. Network Info
Displays your public IP and full local network details:

- Public IP via `ipify.org`
- Local IP, subnet mask, CIDR and broadcast address, one panel per interface
- Usable host range and total available hosts
- Default gateway
- `/24` subnets if the network is larger

### 8. History, Settings and Diagnostics
- **History**: browse past searches and reopen any of them with its full result.
- **Settings**: theme, splash logo, history and scrollback cleaning. They are remembered between sessions.
- **Diagnostics**: checks Python, dependencies, your terminal, the data folder and Internet access, so you can see
  at a glance why something fails. Also available as `shockwavetr doctor`.

### Extra features

- **Automatic history**: every search is saved locally (and can be turned off).
- **Reports**: after any result press `s` to save it as Markdown or JSON, `j` to see the raw JSON, `o` to open links.
- **Clean pages**: choosing an option clears the screen and shows only the new page. The terminal's scrollback is erased too (turn it off in Settings → Clean scrollback).
- **Colour-blindness support**: 5 themes (normal, protanopia, deuteranopia, tritanopia and mono).
- **Parallel execution**: username search scans all 22 platforms at once; domain lookups run their network calls side by side.
- **ASCII banner** of Shockwave when the menu starts (only if your terminal is big enough).

---

## Installation

**Requirements:** Python 3.9+, Git, and a terminal with Unicode and colour for the best experience
(Windows Terminal, iTerm2, GNOME Terminal...).

### Quick start

```bash
git clone https://github.com/patpuralu/ShockwaveTrack.git
cd ShockwaveTrack

# Linux / macOS
chmod +x run_linux.sh
./run_linux.sh

# Windows (Command Prompt)
run_windows.bat
```

The launchers show the Shockwave banner (in colour on Windows 10+ and any modern terminal), create a `.venv`, install what is missing and start the tool. Prefer to do it by hand? Pick your
platform:

<details>
<summary><b>Ubuntu / Debian</b></summary>

<br>

Install Python, `pip`, and virtual-environment support using the system package manager:

```bash
sudo apt update
sudo apt install -y git python3 python3-pip python3-venv
```

Clone the repository and enter its directory:

```bash
git clone https://github.com/patpuralu/ShockwaveTrack.git
cd ShockwaveTrack
```

Create and activate a virtual environment. This is recommended on modern Ubuntu and Debian systems because it avoids the `externally-managed-environment` error:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the dependencies and run the tool:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m shockwavetr
```

Run these `python -m pip` commands after activating `.venv`. Avoid using `sudo pip` or forcing installation into the system Python.

### Optional configuration

The repository includes `.env.example` in its root directory. The Linux launcher copies it to `.env` when the example file is present. You can also create the file manually:

```bash
cp .env.example .env
```

Edit `.env` to add optional settings such as `WHOISXML_API_KEY`. Never commit `.env` or publish API keys; `.gitignore` excludes the private `.env` file while keeping `.env.example` tracked.

</details>

<details>
<summary><b>Windows 10 / 11</b></summary>

<br>

1. Install Python from the official website: https://www.python.org/downloads/windows/
   - During installation, enable **Add Python to PATH**.
2. Open **PowerShell** or **Command Prompt**.
3. Clone the repository and enter its folder (or download the ZIP, extract it and open PowerShell there):

```powershell
git clone https://github.com/patpuralu/ShockwaveTrack.git
cd ShockwaveTrack
```

Create and activate a virtual environment in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation because of its execution policy, use Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

Install the dependencies and run the program:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m shockwavetr
```

Or just double-click `run_windows.bat`.

> [!NOTE]
> Gateway detection uses the route table (`route print`) on Windows, `ip route` on Linux and `route` on macOS.
> Windows command output can vary by language and network configuration, so if something looks off run
> **Diagnostics** and open an issue with what you see.

</details>

<details>
<summary><b>Termux (Android)</b></summary>

<br>

Install Python and Git:

```bash
pkg update
pkg install -y git python
```

Clone the repository and enter its directory:

```bash
git clone https://github.com/patpuralu/ShockwaveTrack.git
cd ShockwaveTrack
```

Install the dependencies with `requirements-termux.txt`. It is the same list without `psutil`, which needs a
compiler on Termux. Network interfaces are then read with the `ip` command:

```bash
python -m pip install -r requirements-termux.txt
python -m shockwavetr
```

</details>

<details>
<summary><b>Install as a command</b></summary>

<br>

```bash
python -m pip install .
shockwavetr --help
```

</details>

---

## Usage

```bash
python -m shockwavetr
```

Press the number of an operation. `h` shows the help, `0` or `q` exits.

| Key | What it does |
|---|---|
| `1` – `9`, `d` | Open that operation straight away (no ENTER). |
| `s` | After a result: save a Markdown or JSON report. |
| `j` | After a result: show the raw JSON. |
| `o` | After a result: open a link (maps, search pages, profiles) in your browser. |
| `ENTER` / `Esc` | Go back one page. |
| `Ctrl+C` | Cancel the current operation. |

### Themes and accessibility

Open **Settings → Theme** (the choice is saved), or set `SHOCKWAVE_COLOR_MODE`.

| Theme | For |
|---|---|
| `normal` | The default Shockwave purple. |
| `protanopia`, `deuteranopia` | Red-green colour blindness: blue / orange palette. |
| `tritanopia` | Blue-yellow colour blindness: teal / red palette. |
| `mono` | No colour at all: bold, dim and underline only. |

Terminals without Unicode fall back to ASCII icons.

---

## Command line

```bash
shockwavetr search 8.8.8.8                  # auto-detects the type
shockwavetr search https://example.com/x    # -> domain
shockwavetr search "Jane Doe"               # -> name

shockwavetr ip                              # your own public IP
shockwavetr ip 8.8.8.8
shockwavetr phone "+34 612 345 678"
shockwavetr phone 612345678 --region ES
shockwavetr domain https://example.com/some/page
shockwavetr username alice bob
shockwavetr name "Jane Doe" --location Valencia --keywords python,linux
shockwavetr network
shockwavetr doctor
shockwavetr history ip_lookup
shockwavetr history --clear

shockwavetr domain example.com -o report.md      # also write a Markdown report
shockwavetr ip 8.8.8.8 --json | jq .country
```

`python -m shockwavetr ...` works the same if you did not install the command.

| Flag | Effect |
|---|---|
| `--json` | Print machine-readable JSON (logs and errors go to stderr, so stdout stays clean). |
| `-o, --output FILE` | Also write the result to `FILE` (`.json`, or `.md` for a Markdown report). |
| `--no-color` | Disable colours (also automatic when `NO_COLOR` is set). Bold and underline stay. |
| `--no-history` | Do not write this query to the local history. |
| `--no-splash` | Skip the big logo when the menu starts. |
| `--debug` | Verbose logs and full tracebacks. |

Exit codes: `0` success, `1` error (or a failed check in `doctor`), `2` usage error, `130` interrupted.

---

## Configuration

Copy `.env.example` to `.env`, or export the variables. Everything is optional. Precedence for every setting:
command line flag > environment variable > saved preference > default.

| Variable | Default | Description |
|---|---|---|
| `WHOISXML_API_KEY` | none | Enables WHOIS data in the domain lookup. Get a key at whoisxmlapi.com. |
| `SHOCKWAVE_TIMEOUT` | `15` | HTTP timeout in seconds. |
| `SHOCKWAVE_RETRIES` | `2` | Retries for failed GET requests. |
| `SHOCKWAVE_USERNAME_TIMEOUT` | `10` | Timeout per platform in username searches. |
| `SHOCKWAVE_USERNAME_WORKERS` | `20` | Parallel requests in username searches. |
| `SHOCKWAVE_HISTORY` | `on` | Set to `off` to never write queries to disk. |
| `SHOCKWAVE_HISTORY_MAX` | `200` | Maximum entries kept per category. |
| `SHOCKWAVE_HISTORY_DIR` | `./history` | Where history is stored (`~/.shockwavetr/history` when installed with pip). |
| `SHOCKWAVE_HOME` | `./data` | Preferences and reports (`~/.shockwavetr` when installed with pip). |
| `SHOCKWAVE_REPORTS_DIR` | `$SHOCKWAVE_HOME/reports` | Where saved reports go. |
| `SHOCKWAVE_COLOR_MODE` | saved / `normal` | `normal`, `protanopia`, `deuteranopia`, `tritanopia` or `mono`. |
| `SHOCKWAVE_SPLASH` | `on` | Show the big logo at start-up when the terminal is large enough. |
| `SHOCKWAVE_CLEAR_SCROLLBACK` | `on` | Also erase the terminal's scrollback when a page is cleared, so you can't scroll up to old pages. |
| `NO_COLOR` | none | Standard switch: disables colours. |

> [!WARNING]
> Never commit your `.env` file or publish API keys. It is already listed in `.gitignore`.

---

## Privacy

What leaves your machine:

| Action | Sent to |
|---|---|
| IP lookup, hosting location in domain lookup | ipwho.is (the IP address) |
| Reverse DNS, DNS records, SPF / DMARC | Your DNS resolver (the IP or domain) |
| TLS certificate check | The domain itself: a TLS connection to port 443, like opening it in a browser |
| Network info, "your own IP" | api.ipify.org (your public IP is requested) |
| Domain lookup with a WHOIS key | whoisxmlapi.com (the domain and your key) |
| Username search | Each platform checked (the username you typed) |
| Phone analysis, name search | Nothing: phone analysis is offline and name search only builds links |

Query history is saved **in plain text** on your machine, and so are the reports you export. Disable history with
`SHOCKWAVE_HISTORY=off`, `--no-history` or Settings → History, or wipe it with `shockwavetr history --clear`.

---

## Responsible use

> [!CAUTION]
> ShockwaveTR is designed for learning, administration and legitimate analysis of public information.
> Respect the law and the terms of service of the services you query. Do not use the results to harass, surveil
> or dox anyone, and verify everything with independent sources.

Data returned by external services may be incomplete or inaccurate. IP geolocation is approximate, and phone
location and carrier data describe the number range, not the person or the device.

Found a security problem? Please report it privately: see [SECURITY.md](SECURITY.md).

---

## Development

```text
ShockwaveTR/
├── shockwavetr/
│   ├── cli.py              command line interface
│   ├── runner.py           runs any lookup (shared by menu and CLI)
│   ├── bootstrap.py        applies saved preferences at start-up
│   ├── settings.py         configuration (env vars / .env)
│   ├── core/               http client, validation, target detection, history,
│   │                       reports, preferences, dns tools, geoip, logging
│   ├── modules/            ip_lookup, phone_lookup, domain_lookup, username_search,
│   │                       name_search, network_info, diagnostics
│   └── ui/                 menu, key reader, renderers, themes, branding
├── tests/
├── scripts/                screenshots.py, make_logo.py
├── docs/                   logo and screenshots used by this README
├── main.py
├── pyproject.toml
└── requirements.txt
```

```bash
python -m unittest discover -s tests -t . -v
```

Contributions are welcome: read [CONTRIBUTING.md](CONTRIBUTING.md) first, and use the issue forms (they ask for the output of `shockwavetr doctor`).

The suite runs offline: network calls are mocked, the TLS check is tested against a local server with a throw-away
certificate (skipped when `openssl` is not available), the single-key reader runs in a real pseudo-terminal
(POSIX only) and the menu is tested with scripted keyboard input. Two documentation tests keep this README honest:
every file it references must exist, and every command and environment variable must be documented.

`python scripts/screenshots.py` and `python scripts/make_logo.py` regenerate the images in `docs/` from the app's
own code. `docs/social-preview.png` is a ready-made 1280×640 card for **Settings → Social preview** on GitHub.

---

## License

Released under the [MIT License](LICENSE).

<details>
  <summary>Credits</summary>

  <p><strong>Original concept by:</strong> <a href="https://github.com/HunxByts">HUNX04</a></p>
  <p><strong>Fork, rewrite & extended version by:</strong> patpuralu</p>
  <p><strong>Maintainer:</strong> patpuralu</p>

</details>
