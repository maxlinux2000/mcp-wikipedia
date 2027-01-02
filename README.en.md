🇪🇸 [Español](README.md) · 🇬🇧 [English](README.en.md) · 🇫🇷 [Français](README.fr.md) · 🇮🇹 [Italiano](README.it.md) · 🇩🇪 [Deutsch](README.de.md)

# 🌐 mcp-wikipedia for KASAII

Offline Wikipedia for your local AI. Serves downloaded Wikipedia ZIM files through Kiwix so the model can look up articles and get them as clean Markdown with their source, instead of guessing. Includes a web interface to search, read and download Wikipedia in any language. Runs on Linux, macOS and Windows, no internet needed.

## What it does

- **Two MCP tools** for the model: `get_article` (reads an article) and `list_articles` (lists candidates). Designed for small local models: examples in the descriptions, disambiguation pages resolved, tolerant of imperfect arguments.
- **Web interface** inside KASAII: search and read articles, add them to the chat, and download or switch Wikipedia editions with a progress bar.
- **Installer with a browser tab**: questions, steps and a download progress bar (bytes done and left, speed, time left).
- **Five languages**: English, Spanish, French, Italian and German, following KASAII's language.
- **Follows the KASAII contract**: no background services; KASAII starts and stops it, and kiwix-serve runs as its child process.

## Screenshots

![An article in the web interface](assets/screenshot-1.png)
*An article in the web interface*

![First-time setup: choosing and downloading Wikipedia](assets/screenshot-2.png)
*First-time setup: choosing and downloading Wikipedia*

![An article inside KASAII, with “Add to chat”](assets/screenshot-3.png)
*An article inside KASAII, with “Add to chat”*

## Installing from the KASAII store

KASAII installs it with one button using the `kasaii.json` card in this repository (`install.sh --home {target} --no-service -y`, or `install.ps1 -Target {target} -NoService`). That install is light: code and dependencies only, in a few minutes. Wikipedia is chosen and downloaded afterwards, in the **first-time setup**: while there is no ZIM (or kiwix-serve is missing, which it can then download), the server announces `setup_url` in `mcp.json`, KASAII shows a ⚙ tab in its 📚 panel, and as soon as a Wikipedia is downloaded the server removes `setup_url` and the normal web interface appears.

Installing from the store asks nothing and needs no administrator password: it uses the Python provided by KASAII (`KASAII_PYTHON`) and puts kiwix-serve in its own folder.

## Manual installation (Linux, macOS and Windows)

| System | Command |
| --- | --- |
| Linux | `./install.sh` or `./install-linux.sh` |
| macOS | `./install.sh` or `./install-macos.sh` |
| Windows | `install-windows.bat` (double-click or from `cmd`) · `powershell -ExecutionPolicy Bypass -File install.ps1` |

The installer **opens a tab in your default browser** (at `http://127.0.0.1:10090` or the next free port) and asks its questions there: install, Wikipedia language and edition. After that everything runs by itself. The tab shows the steps, the log and a progress bar with the percentage, what has been downloaded and what is left (also in exact bytes), the speed and the time left. Tasks with no known size show an animated bar and the elapsed time, so you can see it has not hung. **Stop download** leaves a partial download that can be resumed later.

Without a desktop (for example over SSH), with `-y` or with `--no-browser`, everything happens in the terminal.

```sh
./install.sh --lang es -y        # Spanish Wikipedia, mini edition, no questions
./install.sh --zim nopic         # edition: mini | nopic | maxi | none
./install.sh --no-download       # no ZIM now (download it later from the web interface)
./install.sh --ui-lang fr        # messages in French (es, en, fr, it, de)
./install.sh --no-browser        # terminal only
./install.sh --status            # what is installed, and whether any old service is left
./install.sh --service           # ONLY if you use it without KASAII
./install.sh --help              # all options
```

On Windows, use the same options with `install-windows.bat`.

The installer copies the server to `~/IA/MCP/wikipedia/` (or `$IA_DIR/MCP/wikipedia/`), creates its Python environment, gets kiwix-serve, downloads the chosen Wikipedia and removes the services created by older versions. It does not start anything: **open KASAII or press ▶ in 🧠 → MCP servers**.

## First-time setup

The first time, in the ⚙ tab of the KASAII 📚 panel (or in the Library tab of the web interface), you choose the Wikipedia language and edition, and it downloads with a progress bar. The download can be stopped and resumed. If kiwix-serve were missing, the same page explains it and offers to download it. Once everything is ready, the ⚙ tab disappears and the normal web interface remains.

| Edition | Content |
| --- | --- |
| `mini` | only the introduction of each article (the smallest) |
| `nopic` | full articles, without images (recommended) |
| `maxi` | full articles with images (the largest) |

The English Wikipedia takes tens of GB; other languages much less. With `mini` the model only sees the introductions, so for detailed questions choose `nopic`.

If your system is set to a language KASAII does not have (Swedish, Portuguese…), KASAII shows English, but suggests the Wikipedia in the system language.

Wikipedia text is published under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); images in the `maxi` edition, under their own licences. The setup page says so too.

## Tools

| Tool | In KASAII | What it does |
| --- | --- | --- |
| `get_article(query?, path?, max_words?)` | `wikipedia__get_article` | Returns the article as Markdown, with its title, `path` and source. An exact title opens directly (also without accents, thanks to Wikipedia redirects); otherwise it searches and skips disambiguation pages. If only a disambiguation page is found, it returns the possible articles with their `path`. If the text is cut, it says how to ask for more. |
| `list_articles(query, limit?)` | `wikipedia__list_articles` | Lists titles, `path` and a short snippet, marking disambiguation pages, without reading the articles. |

The names do not repeat "wikipedia" because KASAII already adds the `wikipedia__` prefix: a repeated prefix made small local models loop. The old names (`search_wikipedia`, `wikipedia_list_results`) are still accepted.

## Requirements

| Dependency | How you get it |
| --- | --- |
| Systems | Linux, macOS and Windows, on x64 and ARM64 (Apple Silicon, Raspberry Pi). |
| Python 3.9 or later | From the store, the one KASAII provides (`KASAII_PYTHON`). By hand: Linux: your distribution (`python3`, `python3-venv`). macOS: `xcode-select --install`, Homebrew or python.org. Windows: `winget install -e --id Python.Python.3.12` or python.org. The installer explains it if it is missing. |
| kiwix-serve (kiwix-tools) | **Downloaded automatically** by the installer into `bin/`. On Linux you can also use `sudo apt install kiwix-tools`. |
| Disk space | From a few hundred MB to tens of GB, depending on the language and edition (the real size is shown before downloading). |

## Web interface

The server announces its address in `mcp.json` → `web_url` every time it starts, and KASAII shows it in its 📚 panel. Outside KASAII, open that address in a browser (it is also printed in the log).

- **Search**: results with snippets, the article in Markdown, adjustable word count, **Open in Kiwix** and **Add to chat** (outside KASAII it copies to the clipboard).
- **Library**: installed ZIM files (use, delete, resume partial downloads) and download of other editions or languages. The download continues even if you close the page.
- **Status and settings**: addresses, kiwix-serve, token, Wikipedia language and word limits.

## Configuration

Everything is in `mcp-wikipedia.env`, inside the server folder (one `KEY=value` line per setting). Environment variables with the same name take precedence.

| Key | Default | Use |
| --- | --- | --- |
| `WIKI_LANG` | KASAII's language (or the system's, if it is not one of the five) | Wikipedia language; the newest ZIM in that language is used |
| `WIKI_ZIM` | (empty) | Pins a specific ZIM (name in `zim/` or a path) |
| `WIKI_ZIM_DIR` | `zim/` | Folder of the ZIM files (for example an external disk) |
| `KIWIX_SERVE` | (empty) | Path to kiwix-serve if it is not in `bin/` |
| `DEFAULT_MAX_WORDS` / `MAX_WORDS_LIMIT` | 1000 / 8000 | Size of the extracts |
| `MCP_WIKIPEDIA_TOKEN` | (empty) | Optional Bearer token; `mcp.json` announces it with `token_env` |
| `MCP_PORT` / `KIWIX_PORT` | (empty) | Fixed ports; empty means automatic (above 10000) |
| `KIWIX_TOOLS_VERSION` | (empty) | Pins the kiwix-tools version the installer downloads (empty = newest). Its published checksum is always required (`.sha256`, or the `.md5` Kiwix publishes if there is none). |
| `MCP_TIMEOUT`, `MCP_CORS_ORIGINS`, `WIKI_ZIM_MIRROR` | 30, local only, dumps.wikimedia.org | Advanced |

## Languages

Everything the user sees is available in English, Spanish, French and Italian.

| Part | Where the language comes from |
| --- | --- |
| Installer (terminal, browser tab, `--help`) | `--ui-lang`; otherwise `KASAII_LANG`; otherwise the system language (if it is one of the five); otherwise English |
| Server log | `KASAII_LANG` at start-up (or the system language) |
| Tool errors and notices, and the "Source" line | `X-Kasaii-Lang` or `Accept-Language` headers of each call |
| Web interface | `?lang=`; `postMessage({type: 'kasaii:lang'})` changes it live |
| `mcp.json` | `display_name` and `description` as an `{es, en, fr, it, de}` table |

A language that is not one of the five is treated as English. The tool descriptions read by the model stay in English, but they say which language the ZIM is in.

The texts are in `src/i18n/{es,en,fr,it,de}.json` (Spanish is the source text), and `scripts/check_i18n.py` checks that all five have the same keys and placeholders, that `kasaii.json` has all five languages and that the five READMEs start with the flag bar; CI runs it on Linux, macOS and Windows.

## How it runs

1. Checks that no other instance is running (file lock); a second one exits with a clear error.
2. Stops any kiwix-serve left over from a previous start.
3. Starts kiwix-serve **as its child process** and waits until it answers.
4. Opens its port: the previous one if free, otherwise the next free one between 10000 and 11999 (ports blocked by browsers, such as 10080, are skipped).
5. **Then** writes `mcp.json` atomically with the real `url` and `web_url`, keeping `enabled` and any keys it does not know.
6. Serves MCP on `/mcp` and the web interface on `/`, on the same port.
7. On SIGTERM (or Ctrl+C) it stops kiwix-serve and exits. On Windows, `taskkill /T /F` ends the whole tree.

Without kiwix-serve or without a ZIM it still starts, in **limited mode**: the web interface works (so you can download a ZIM) and the tools explain what is missing.

Example `mcp.json` after start-up:

```json
{
  "name": "wikipedia",
  "display_name": {"es": "Wikipedia", "en": "Wikipedia", "fr": "Wikipedia", "it": "Wikipedia", "de": "Wikipedia"},
  "description": {"en": "Local Wikipedia (Kiwix): articles in Markdown with their source, no internet needed", "es": "…", "fr": "…", "it": "…", "de": "…"},
  "icon": "🌐",
  "icon_url": "http://127.0.0.1:10003/icon.svg",
  "enabled": true,
  "transport": "streamable-http",
  "url": "http://127.0.0.1:10003/mcp",
  "web_url": "http://127.0.0.1:10003/",
  "port": 10003,
  "path": "/mcp",
  "kiwix_port": 10002,
  "version": "2.0.4"
}
```

## Folder layout

```text
~/IA/MCP/wikipedia/
├── mcp.json                  written by the server at start-up
├── start-mcp-wikipedia.sh    Linux/macOS launcher
├── start-mcp-wikipedia.bat   Windows launcher
├── mcp-wikipedia.env         configuration
├── .venv/                    Python environment
├── bin/kiwix-serve[.exe]     if the installer downloaded it
├── zim/*.zim                 the downloaded Wikipedia
└── src/                      server, web interface and texts in five languages
```

Repository extras: `kasaii.json` (KASAII store card) and `assets/` (icon and screenshots).

## Checking it with KASAII

```sh
kasaii mcp list                         # "managed": true
kasaii mcp start wikipedia              # ✅ MCP … at http://127.0.0.1:<port>/mcp
tail -f ~/IA/logs/mcp-wikipedia.log     # includes the kiwix-serve log
kasaii mcp stop wikipedia
pgrep -fa "MCP/wikipedia"               # nothing must be left (not even kiwix-serve)
kasaii services list                    # no service of its own
```

From the command line, with the server running:

```sh
~/IA/MCP/wikipedia/.venv/bin/python ~/IA/MCP/wikipedia/src/wiki.py "Marie Curie"
~/IA/MCP/wikipedia/.venv/bin/python ~/IA/MCP/wikipedia/src/wiki.py --list "relativity"
```

## Uninstalling

```sh
./install.sh --uninstall              # deletes the folder, including the ZIM files
./install.sh --uninstall --keep-zim   # keeps the ZIM files (they can take tens of GB)
```

## Changes from 1.x

- No systemd: `kiwix-wiki.service` and `wikipedia-mcp.service` are gone (the installer removes them); kiwix-serve is a child of the server.
- Cross-platform: search moved from `buscar_wiki.sh` (bash + curl) to Python; installers for Linux, macOS and Windows; kiwix-tools is downloaded if missing.
- Configuration in `mcp-wikipedia.env`; the token moves from `mcp.env`/`MCP_TOKEN` to `MCP_WIKIPEDIA_TOKEN`.
- `mcp.json` is written by the server with the real `url` after opening the port, and adds `web_url`.
- New web interface, installer with a browser tab, five languages, and the tools `get_article` and `list_articles` (formerly `search_wikipedia`).

## Licence

mcp-wikipedia is free software, released under the **GPL-3.0-or-later** licence (GNU General Public License, version 3 or later). The full text is in [`LICENSE`](LICENSE), and the third-party components it downloads (kiwix-tools, Python libraries and Wikipedia itself) are listed in [`THIRD_PARTY.md`](THIRD_PARTY.md) with their licence and origin.

Copyright (C) 2026 maxlinux2000.

Wikipedia is a trademark of the Wikimedia Foundation. This project is not affiliated with or endorsed by the Wikimedia Foundation or Kiwix. Article content comes from Wikipedia under its own licence (CC BY-SA).
