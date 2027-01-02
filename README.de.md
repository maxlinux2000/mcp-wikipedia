🇪🇸 [Español](README.md) · 🇬🇧 [English](README.en.md) · 🇫🇷 [Français](README.fr.md) · 🇮🇹 [Italiano](README.it.md) · 🇩🇪 [Deutsch](README.de.md)

# 🌐 mcp-wikipedia für KASAII

Offline-Wikipedia für deine lokale KI. Stellt heruntergeladene ZIM-Dateien der Wikipedia über Kiwix bereit, damit das Modell Artikel nachschlagen kann und sie als sauberes Markdown mit Quellenangabe erhält, statt zu raten. Mit einer Weboberfläche zum Suchen, Lesen und Herunterladen der Wikipedia in jeder Sprache. Läuft unter Linux, macOS und Windows, ohne Internet.

## Was es macht

- **Zwei MCP-Werkzeuge** für das Modell: `get_article` (liest einen Artikel) und `list_articles` (listet Kandidaten auf). Für kleine lokale Modelle gedacht: Beispiele in den Beschreibungen, aufgelöste Begriffsklärungsseiten und Toleranz gegenüber ungenauen Argumenten.
- **Weboberfläche** in KASAII: Artikel suchen und lesen, zum Chat hinzufügen und Ausgaben der Wikipedia mit Fortschrittsbalken herunterladen oder wechseln.
- **Installationsprogramm mit Browser-Tab**: Fragen, Schritte und ein Fortschrittsbalken für den Download (erledigte und verbleibende Bytes, Geschwindigkeit, Restzeit).
- **Fünf Sprachen**: Deutsch, Spanisch, Englisch, Französisch und Italienisch, je nach Sprache von KASAII.
- **Hält den KASAII-Vertrag ein**: keine Hintergrunddienste; KASAII startet und beendet es, und kiwix-serve läuft als sein Kindprozess.

## Bildschirmfotos

![Ein Artikel in der Weboberfläche](assets/screenshot-1.png)
*Ein Artikel in der Weboberfläche*

![Ersteinrichtung: Wikipedia auswählen und herunterladen](assets/screenshot-2.png)
*Ersteinrichtung: Wikipedia auswählen und herunterladen*

![Ein Artikel in KASAII, mit „Zum Chat hinzufügen“](assets/screenshot-3.png)
*Ein Artikel in KASAII, mit „Zum Chat hinzufügen“*

## Installation aus dem KASAII-Store

KASAII installiert es mit einem Klick anhand der Karte `kasaii.json` in diesem Repository (`install.sh --home {target} --no-service -y` bzw. `install.ps1 -Target {target} -NoService`). Diese Installation ist leicht: nur Code und Abhängigkeiten, in wenigen Minuten. Die Wikipedia wird danach in der **Ersteinrichtung** ausgewählt und heruntergeladen: Solange es keine ZIM-Datei gibt (oder kiwix-serve fehlt, das sie dann herunterladen kann), meldet der Server `setup_url` in `mcp.json`, KASAII zeigt einen ⚙-Tab in seinem 📚-Bereich, und sobald eine Wikipedia heruntergeladen ist, entfernt der Server `setup_url` und die normale Weboberfläche erscheint.

Die Installation aus dem Store fragt nichts und braucht kein Administratorpasswort: Sie verwendet das Python von KASAII (`KASAII_PYTHON`) und legt kiwix-serve in den eigenen Ordner.

## Manuelle Installation (Linux, macOS und Windows)

| System | Befehl |
| --- | --- |
| Linux | `./install.sh` oder `./install-linux.sh` |
| macOS | `./install.sh` oder `./install-macos.sh` |
| Windows | `install-windows.bat` (Doppelklick oder aus `cmd`) · `powershell -ExecutionPolicy Bypass -File install.ps1` |

Das Installationsprogramm **öffnet einen Tab in deinem Standardbrowser** (unter `http://127.0.0.1:10090` oder dem nächsten freien Port) und stellt dort seine Fragen: Installation, Sprache und Ausgabe der Wikipedia. Danach läuft alles von selbst. Der Tab zeigt die Schritte, das Protokoll und einen Fortschrittsbalken mit Prozentsatz, bereits Heruntergeladenem und Verbleibendem (auch in genauen Bytes), Geschwindigkeit und Restzeit. Aufgaben ohne bekannte Größe zeigen einen animierten Balken und die verstrichene Zeit, damit du siehst, dass sich nichts aufgehängt hat. **Download anhalten** hinterlässt einen unvollständigen Download, der sich später fortsetzen lässt.

Ohne Desktop (zum Beispiel über SSH), mit `-y` oder mit `--no-browser` läuft alles im Terminal.

```sh
./install.sh --lang de -y        # deutsche Wikipedia, Ausgabe mini, ohne Fragen
./install.sh --zim nopic         # Ausgabe: mini | nopic | maxi | none
./install.sh --no-download       # jetzt keine ZIM-Datei (später in der Weboberfläche herunterladen)
./install.sh --ui-lang de        # Meldungen auf Deutsch (es, en, fr, it, de)
./install.sh --no-browser        # nur Terminal
./install.sh --status            # was installiert ist und ob noch ein alter Dienst übrig ist
./install.sh --service           # NUR wenn du es ohne KASAII verwendest
./install.sh --help              # alle Optionen
```

Unter Windows gelten dieselben Optionen für `install-windows.bat`.

Das Installationsprogramm kopiert den Server nach `~/IA/MCP/wikipedia/` (oder `$IA_DIR/MCP/wikipedia/`), legt seine Python-Umgebung an, besorgt kiwix-serve, lädt die gewählte Wikipedia herunter und entfernt die Dienste älterer Versionen. Es startet nichts: **Öffne KASAII oder drücke ▶ in 🧠 → MCP-Server**.

## Ersteinrichtung

Beim ersten Mal wählst du im ⚙-Tab des 📚-Bereichs von KASAII (oder im Tab „Bibliothek“ der Weboberfläche) Sprache und Ausgabe der Wikipedia, und sie wird mit Fortschrittsbalken heruntergeladen. Der Download lässt sich anhalten und fortsetzen. Falls kiwix-serve fehlt, erklärt das dieselbe Seite und bietet den Download an. Sobald alles bereit ist, verschwindet der ⚙-Tab und die normale Weboberfläche bleibt.

| Ausgabe | Inhalt |
| --- | --- |
| `mini` | nur die Einleitung jedes Artikels (die kleinste) |
| `nopic` | vollständige Artikel ohne Bilder (empfohlen) |
| `maxi` | vollständige Artikel mit Bildern (die größte) |

Die englische Wikipedia belegt mehrere zehn GB, die deutsche ebenfalls viele GB, andere Sprachen deutlich weniger. Mit `mini` sieht das Modell nur die Einleitungen; für ausführliche Fragen wähle `nopic`.

Ist dein System auf eine Sprache eingestellt, die KASAII nicht hat (Schwedisch, Portugiesisch…), zeigt KASAII Englisch an, schlägt aber die Wikipedia in der Sprache des Systems vor.

Die Texte der Wikipedia stehen unter [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); die Bilder der Ausgabe `maxi` unter ihren eigenen Lizenzen. Das steht auch auf der Einrichtungsseite.

## Werkzeuge

| Werkzeug | In KASAII | Was es macht |
| --- | --- | --- |
| `get_article(query?, path?, max_words?)` | `wikipedia__get_article` | Gibt den Artikel als Markdown zurück, mit Titel, `path` und Quelle. Ein genauer Titel wird direkt geöffnet (auch ohne Akzente, dank der Weiterleitungen der Wikipedia); sonst wird gesucht und Begriffsklärungsseiten werden übersprungen. Wird nur eine Begriffsklärungsseite gefunden, liefert es die möglichen Artikel mit ihrem `path`. Ist der Text gekürzt, sagt es, wie man mehr anfordert. |
| `list_articles(query, limit?)` | `wikipedia__list_articles` | Listet Titel, `path` und einen kurzen Auszug auf und markiert Begriffsklärungsseiten, ohne die Artikel zu lesen. |

Die Namen wiederholen „wikipedia“ nicht, weil KASAII schon das Präfix `wikipedia__` hinzufügt: Ein doppeltes Präfix brachte kleine lokale Modelle in Endlosschleifen. Die alten Namen (`search_wikipedia`, `wikipedia_list_results`) werden weiterhin akzeptiert.

## Voraussetzungen

| Abhängigkeit | Wie du sie bekommst |
| --- | --- |
| Systeme | Linux, macOS und Windows, auf x64 und ARM64 (Apple Silicon, Raspberry Pi). |
| Python 3.9 oder neuer | Aus dem Store das von KASAII (`KASAII_PYTHON`). Von Hand: Linux: deine Distribution (`python3`, `python3-venv`). macOS: `xcode-select --install`, Homebrew oder python.org. Windows: `winget install -e --id Python.Python.3.12` oder python.org. Das Installationsprogramm erklärt es, falls es fehlt. |
| kiwix-serve (kiwix-tools) | Wird vom Installationsprogramm **automatisch** nach `bin/` heruntergeladen. Unter Linux geht auch `sudo apt install kiwix-tools`. |
| Speicherplatz | Von einigen hundert MB bis zu mehreren zehn GB, je nach Sprache und Ausgabe (die tatsächliche Größe wird vor dem Download angezeigt). |

## Weboberfläche

Der Server meldet seine Adresse bei jedem Start in `mcp.json` → `web_url`, und KASAII zeigt sie in seinem 📚-Bereich an. Außerhalb von KASAII öffnest du diese Adresse im Browser (sie steht auch im Protokoll).

- **Suchen**: Ergebnisse mit Auszügen, der Artikel in Markdown, einstellbare Wortzahl, **In Kiwix öffnen** und **Zum Chat hinzufügen** (außerhalb von KASAII wird in die Zwischenablage kopiert).
- **Bibliothek**: installierte ZIM-Dateien (verwenden, löschen, unvollständige Downloads fortsetzen) und Download weiterer Ausgaben oder Sprachen. Der Download läuft weiter, auch wenn du die Seite schließt.
- **Status und Einstellungen**: Adressen, kiwix-serve, Token, Sprache der Wikipedia und Wortgrenzen.

## Konfiguration

Alles steht in `mcp-wikipedia.env` im Ordner des Servers (eine Zeile `SCHLÜSSEL=Wert` pro Einstellung). Gleichnamige Umgebungsvariablen haben Vorrang.

| Schlüssel | Standard | Verwendung |
| --- | --- | --- |
| `WIKI_LANG` | die Sprache von KASAII (oder die des Systems, wenn sie nicht eine der fünf ist) | Sprache der Wikipedia; es wird die neueste ZIM-Datei dieser Sprache verwendet |
| `WIKI_ZIM` | (leer) | Legt eine bestimmte ZIM-Datei fest (Name in `zim/` oder Pfad) |
| `WIKI_ZIM_DIR` | `zim/` | Ordner der ZIM-Dateien (zum Beispiel eine externe Festplatte) |
| `KIWIX_SERVE` | (leer) | Pfad zu kiwix-serve, falls es nicht in `bin/` liegt |
| `DEFAULT_MAX_WORDS` / `MAX_WORDS_LIMIT` | 1000 / 8000 | Größe der Auszüge |
| `MCP_WIKIPEDIA_TOKEN` | (leer) | Optionaler Bearer-Token; `mcp.json` meldet ihn mit `token_env` |
| `MCP_PORT` / `KIWIX_PORT` | (leer) | Feste Ports; leer bedeutet automatisch (über 10000) |
| `KIWIX_TOOLS_VERSION` | (leer) | Legt die Version von kiwix-tools fest, die das Installationsprogramm herunterlädt (leer = neueste). Die veröffentlichte Prüfsumme ist immer Pflicht (`.sha256` oder, falls es keine gibt, die `.md5`, die Kiwix veröffentlicht). |
| `MCP_TIMEOUT`, `MCP_CORS_ORIGINS`, `WIKI_ZIM_MIRROR` | 30, nur lokal, dumps.wikimedia.org | Für Fortgeschrittene |

## Sprachen

Alles, was der Benutzer sieht, gibt es auf Spanisch, Englisch, Französisch, Italienisch und Deutsch.

| Teil | Woher die Sprache kommt |
| --- | --- |
| Installationsprogramm (Terminal, Browser-Tab, `--help`) | `--ui-lang`; sonst `KASAII_LANG`; sonst die Systemsprache (wenn sie eine der fünf ist); sonst Englisch |
| Serverprotokoll | `KASAII_LANG` beim Start (oder die Systemsprache) |
| Fehler und Hinweise der Werkzeuge sowie die Zeile „Quelle“ | Header `X-Kasaii-Lang` oder `Accept-Language` jedes Aufrufs |
| Weboberfläche | `?lang=`; `postMessage({type: 'kasaii:lang'})` ändert sie sofort |
| `mcp.json` | `display_name` und `description` als Tabelle `{es, en, fr, it, de}` |

Eine Sprache, die nicht eine der fünf ist, wird wie Englisch behandelt. Die Werkzeugbeschreibungen, die das Modell liest, bleiben auf Englisch, nennen aber die Sprache der ZIM-Datei.

Die Texte liegen in `src/i18n/{es,en,fr,it,de}.json` (Spanisch ist der Ausgangstext), und `scripts/check_i18n.py` prüft, dass alle fünf dieselben Schlüssel und Platzhalter haben, dass `kasaii.json` alle fünf Sprachen enthält und dass die fünf README mit der Flaggenleiste beginnen; die CI führt es unter Linux, macOS und Windows aus.

## Wie es läuft

1. Prüft, dass keine andere Instanz läuft (Dateisperre); eine zweite beendet sich mit einer klaren Fehlermeldung.
2. Beendet ein von einem früheren Start übrig gebliebenes kiwix-serve.
3. Startet kiwix-serve **als seinen Kindprozess** und wartet, bis es antwortet.
4. Öffnet seinen Port: den vorherigen, wenn er frei ist, sonst den nächsten freien zwischen 10000 und 11999 (von Browsern gesperrte Ports wie 10080 werden übersprungen).
5. Schreibt **danach** `mcp.json` atomar mit der echten `url` und `web_url` und behält `enabled` sowie unbekannte Schlüssel bei.
6. Stellt MCP unter `/mcp` und die Weboberfläche unter `/` bereit, auf demselben Port.
7. Bei SIGTERM (oder Strg+C) beendet es kiwix-serve und sich selbst. Unter Windows beendet `taskkill /T /F` den ganzen Prozessbaum.

Ohne kiwix-serve oder ohne ZIM-Datei startet es trotzdem, im **eingeschränkten Modus**: Die Weboberfläche funktioniert (so kannst du eine ZIM-Datei herunterladen), und die Werkzeuge erklären, was fehlt.

Beispiel für `mcp.json` nach dem Start:

```json
{
  "name": "wikipedia",
  "display_name": {"es": "Wikipedia", "en": "Wikipedia", "fr": "Wikipedia", "it": "Wikipedia", "de": "Wikipedia"},
  "description": {"de": "Lokale Wikipedia (Kiwix): Artikel in Markdown mit Quellenangabe, ohne Internet", "es": "…", "en": "…", "fr": "…", "it": "…"},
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

## Ordnerstruktur

```text
~/IA/MCP/wikipedia/
├── mcp.json                  schreibt der Server beim Start
├── start-mcp-wikipedia.sh    Starter für Linux/macOS
├── start-mcp-wikipedia.bat   Starter für Windows
├── mcp-wikipedia.env         Konfiguration
├── .venv/                    Python-Umgebung
├── bin/kiwix-serve[.exe]     falls das Installationsprogramm es heruntergeladen hat
├── zim/*.zim                 die heruntergeladene Wikipedia
└── src/                      Server, Weboberfläche und Texte in fünf Sprachen
```

Zusätzlich im Repository: `kasaii.json` (Karte für den KASAII-Store) und `assets/` (Symbol und Bildschirmfotos).

## Prüfen mit KASAII

```sh
kasaii mcp list                         # "managed": true
kasaii mcp start wikipedia              # ✅ MCP … unter http://127.0.0.1:<Port>/mcp
tail -f ~/IA/logs/mcp-wikipedia.log     # enthält auch das Protokoll von kiwix-serve
kasaii mcp stop wikipedia
pgrep -fa "MCP/wikipedia"               # es darf nichts übrig bleiben (auch kein kiwix-serve)
kasaii services list                    # kein eigener Dienst
```

Von der Befehlszeile aus, bei laufendem Server:

```sh
~/IA/MCP/wikipedia/.venv/bin/python ~/IA/MCP/wikipedia/src/wiki.py "Marie Curie"
~/IA/MCP/wikipedia/.venv/bin/python ~/IA/MCP/wikipedia/src/wiki.py --list "Relativitätstheorie"
```

## Deinstallieren

```sh
./install.sh --uninstall              # löscht den Ordner, einschließlich der ZIM-Dateien
./install.sh --uninstall --keep-zim   # behält die ZIM-Dateien (sie können mehrere zehn GB belegen)
```

## Änderungen gegenüber 1.x

- Kein systemd mehr: `kiwix-wiki.service` und `wikipedia-mcp.service` entfallen (das Installationsprogramm entfernt sie); kiwix-serve ist ein Kindprozess des Servers.
- Plattformübergreifend: Die Suche wechselt von `buscar_wiki.sh` (bash + curl) zu Python; Installationsprogramme für Linux, macOS und Windows; kiwix-tools wird heruntergeladen, falls es fehlt.
- Konfiguration in `mcp-wikipedia.env`; der Token wechselt von `mcp.env`/`MCP_TOKEN` zu `MCP_WIKIPEDIA_TOKEN`.
- `mcp.json` schreibt der Server mit der echten `url`, nachdem er den Port geöffnet hat, und fügt `web_url` hinzu.
- Neue Weboberfläche, Installationsprogramm mit Browser-Tab, fünf Sprachen und die Werkzeuge `get_article` und `list_articles` (früher `search_wikipedia`).

## Lizenz

mcp-wikipedia ist freie Software und steht unter der Lizenz **GPL-3.0-or-later** (GNU General Public License, Version 3 oder neuer). Der vollständige Text steht in [`LICENSE`](LICENSE), und die Fremdkomponenten, die es herunterlädt (kiwix-tools, Python-Bibliotheken und die Wikipedia selbst), sind mit Lizenz und Herkunft in [`THIRD_PARTY.md`](THIRD_PARTY.md) aufgeführt.

Copyright (C) 2026 maxlinux2000.

Wikipedia ist eine Marke der Wikimedia Foundation. Dieses Projekt ist weder mit der Wikimedia Foundation noch mit Kiwix verbunden oder von ihnen unterstützt. Die Artikelinhalte stammen aus der Wikipedia und stehen unter deren eigener Lizenz (CC BY-SA).
