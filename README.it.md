🇪🇸 [Español](README.md) · 🇬🇧 [English](README.en.md) · 🇫🇷 [Français](README.fr.md) · 🇮🇹 [Italiano](README.it.md) · 🇩🇪 [Deutsch](README.de.md)

# 🌐 mcp-wikipedia per KASAII

Wikipedia offline per la tua IA locale. Serve i file ZIM di Wikipedia scaricati tramite Kiwix, così il modello consulta gli articoli e li riceve in Markdown pulito con la fonte, invece di inventare. Include un'interfaccia web per cercare, leggere e scaricare Wikipedia in qualsiasi lingua. Funziona su Linux, macOS e Windows, senza internet.

## Cosa fa

- **Due strumenti MCP** per il modello: `get_article` (legge un articolo) e `list_articles` (elenca i candidati). Pensati per i modelli locali piccoli: esempi nelle descrizioni, pagine di disambiguazione risolte, tolleranza verso argomenti imperfetti.
- **Interfaccia web** dentro KASAII: cercare e leggere articoli, aggiungerli alla chat, scaricare o cambiare Wikipedia con una barra di avanzamento.
- **Installer con una scheda del browser**: domande, passaggi e barra di avanzamento del download (byte scaricati e mancanti, velocità, tempo residuo).
- **Cinque lingue**: italiano, inglese, spagnolo, francese e tedesco, secondo la lingua di KASAII.
- **Rispetta il contratto di KASAII**: nessun servizio in background; KASAII lo avvia e lo ferma, e kiwix-serve gira come suo processo figlio.

## Screenshot

![Un articolo nell'interfaccia web](assets/screenshot-1.png)
*Un articolo nell'interfaccia web*

![La configurazione iniziale: scegliere e scaricare Wikipedia](assets/screenshot-2.png)
*La configurazione iniziale: scegliere e scaricare Wikipedia*

![Un articolo dentro KASAII, con «Aggiungi alla chat»](assets/screenshot-3.png)
*Un articolo dentro KASAII, con «Aggiungi alla chat»*

## Installazione dallo store di KASAII

KASAII lo installa con un clic grazie alla scheda `kasaii.json` di questo repository (`install.sh --home {target} --no-service -y`, o `install.ps1 -Target {target} -NoService`). Questa installazione è leggera: solo codice e dipendenze, in pochi minuti. La Wikipedia si sceglie e si scarica dopo, nella **configurazione iniziale**: finché non c'è nessuno ZIM (o manca kiwix-serve, che allora si può scaricare lì stesso), il server annuncia `setup_url` in `mcp.json`, KASAII mostra una scheda ⚙ nel suo pannello 📚 e, appena si scarica una Wikipedia, il server toglie `setup_url` e compare l'interfaccia web normale.

L'installazione dallo store non chiede nulla e non richiede la password di amministratore: usa il Python fornito da KASAII (`KASAII_PYTHON`) e mette kiwix-serve nella propria cartella.

## Installazione manuale (Linux, macOS e Windows)

| Sistema | Comando |
| --- | --- |
| Linux | `./install.sh` o `./install-linux.sh` |
| macOS | `./install.sh` o `./install-macos.sh` |
| Windows | `install-windows.bat` (doppio clic o da `cmd`) · `powershell -ExecutionPolicy Bypass -File install.ps1` |

L'installer **apre una scheda nel browser predefinito** (su `http://127.0.0.1:10090` o la porta libera successiva) e lì fa le domande: installare, lingua e versione di Wikipedia. Poi tutto procede da solo. La scheda mostra i passaggi, il registro e una barra di avanzamento con la percentuale, quanto è stato scaricato e quanto manca (anche in byte esatti), la velocità e il tempo residuo. Le attività senza dimensione nota mostrano una barra animata e il tempo trascorso, così si vede che non si è bloccato. **Ferma download** lascia un download parziale da riprendere più tardi.

Senza desktop (per esempio via SSH), con `-y` o con `--no-browser`, tutto avviene nel terminale.

```sh
./install.sh --lang it -y        # Wikipedia in italiano, versione mini, senza domande
./install.sh --zim nopic         # versione: mini | nopic | maxi | none
./install.sh --no-download       # nessuno ZIM per ora (si scarica più tardi dall'interfaccia web)
./install.sh --ui-lang it        # messaggi in italiano (es, en, fr, it, de)
./install.sh --no-browser        # solo terminale
./install.sh --status            # cosa è installato e se resta qualche vecchio servizio
./install.sh --service           # SOLO se lo usi senza KASAII
./install.sh --help              # tutte le opzioni
```

Su Windows, le stesse opzioni con `install-windows.bat`.

L'installer copia il server in `~/IA/MCP/wikipedia/` (o `$IA_DIR/MCP/wikipedia/`), crea il suo ambiente Python, ottiene kiwix-serve, scarica la Wikipedia scelta e rimuove i servizi creati dalle versioni precedenti. Non avvia nulla: **apri KASAII o premi ▶ in 🧠 → Server MCP**.

## Configurazione iniziale

La prima volta, nella scheda ⚙ del pannello 📚 di KASAII (o nella scheda Biblioteca dell'interfaccia web), scegli la lingua e la versione di Wikipedia, che si scarica con una barra di avanzamento. Il download si può fermare e riprendere. Se mancasse kiwix-serve, la stessa pagina lo spiega e offre di scaricarlo. Quando tutto è pronto, la scheda ⚙ scompare e resta l'interfaccia web normale.

| Versione | Contenuto |
| --- | --- |
| `mini` | solo l'introduzione di ogni articolo (la più piccola) |
| `nopic` | articoli completi, senza immagini (consigliata) |
| `maxi` | articoli completi con immagini (la più grande) |

La Wikipedia in inglese occupa decine di GB; le altre lingue molto meno. Con `mini` il modello vede solo le introduzioni: per domande dettagliate scegli `nopic`.

Se il sistema è in una lingua che KASAII non ha (svedese, portoghese…), KASAII si vede in inglese, ma propone la Wikipedia nella lingua del sistema.

Il testo di Wikipedia è pubblicato con licenza [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); le immagini della versione `maxi`, con la licenza di ciascuna. La pagina di configurazione lo ricorda.

## Strumenti

| Strumento | In KASAII | Cosa fa |
| --- | --- | --- |
| `get_article(query?, path?, max_words?)` | `wikipedia__get_article` | Restituisce l'articolo in Markdown, con titolo, `path` e fonte. Un titolo esatto si apre direttamente (anche senza accenti, grazie ai redirect di Wikipedia); altrimenti cerca ed evita le pagine di disambiguazione. Se trova solo una disambiguazione, restituisce gli articoli possibili con il loro `path`. Se il testo viene troncato, spiega come chiederne di più. |
| `list_articles(query, limit?)` | `wikipedia__list_articles` | Elenca titoli, `path` e un breve estratto, segnalando le disambiguazioni, senza leggere gli articoli. |

I nomi non ripetono «wikipedia» perché KASAII aggiunge già il prefisso `wikipedia__`: un prefisso ripetuto mandava in loop i modelli locali piccoli. I vecchi nomi (`search_wikipedia`, `wikipedia_list_results`) sono ancora accettati.

## Requisiti

| Dipendenza | Come ottenerla |
| --- | --- |
| Sistemi | Linux, macOS e Windows, su x64 e ARM64 (Apple Silicon, Raspberry Pi). |
| Python 3.9 o successivo | Dallo store, quello fornito da KASAII (`KASAII_PYTHON`). A mano: Linux: la tua distribuzione (`python3`, `python3-venv`). macOS: `xcode-select --install`, Homebrew o python.org. Windows: `winget install -e --id Python.Python.3.12` o python.org. L'installer lo spiega se manca. |
| kiwix-serve (kiwix-tools) | **Scaricato automaticamente** dall'installer in `bin/`. Su Linux va bene anche `sudo apt install kiwix-tools`. |
| Spazio su disco | Da qualche centinaio di MB a decine di GB, secondo la lingua e la versione (la dimensione reale si vede prima del download). |

## Interfaccia web

Il server annuncia il suo indirizzo in `mcp.json` → `web_url` a ogni avvio, e KASAII lo mostra nel suo pannello 📚. Fuori da KASAII, apri quell'indirizzo nel browser (compare anche nel registro).

- **Cerca**: risultati con estratto, l'articolo in Markdown, numero di parole regolabile, **Apri in Kiwix** e **Aggiungi alla chat** (fuori da KASAII copia negli appunti).
- **Biblioteca**: file ZIM installati (usare, eliminare, riprendere i download parziali) e download di altre versioni o lingue. Il download continua anche se chiudi la pagina.
- **Stato e impostazioni**: indirizzi, kiwix-serve, token, lingua della Wikipedia e limiti di parole.

## Configurazione

Tutto è in `mcp-wikipedia.env`, nella cartella del server (una riga `CHIAVE=valore` per impostazione). Le variabili d'ambiente con lo stesso nome hanno la precedenza.

| Chiave | Predefinito | Uso |
| --- | --- | --- |
| `WIKI_LANG` | la lingua di KASAII (o quella del sistema, se non è una delle cinque) | Lingua della Wikipedia; si usa lo ZIM più recente in quella lingua |
| `WIKI_ZIM` | (vuoto) | Fissa uno ZIM preciso (nome in `zim/` o percorso) |
| `WIKI_ZIM_DIR` | `zim/` | Cartella dei file ZIM (per esempio un disco esterno) |
| `KIWIX_SERVE` | (vuoto) | Percorso di kiwix-serve se non è in `bin/` |
| `DEFAULT_MAX_WORDS` / `MAX_WORDS_LIMIT` | 1000 / 8000 | Dimensione degli estratti |
| `MCP_WIKIPEDIA_TOKEN` | (vuoto) | Token Bearer facoltativo; `mcp.json` lo annuncia con `token_env` |
| `MCP_PORT` / `KIWIX_PORT` | (vuoto) | Porte fisse; vuoto = automatico (sopra 10000) |
| `KIWIX_TOOLS_VERSION` | (vuoto) | Fissa la versione di kiwix-tools scaricata (vuoto = la più recente). Il suo checksum pubblicato è sempre obbligatorio (`.sha256` o, se manca, il `.md5` pubblicato da Kiwix). |
| `MCP_TIMEOUT`, `MCP_CORS_ORIGINS`, `WIKI_ZIM_MIRROR` | 30, solo questo computer, dumps.wikimedia.org | Avanzato |

## Lingue

Tutto ciò che vede l'utente è disponibile in italiano, inglese, spagnolo e francese.

| Parte | Da dove viene la lingua |
| --- | --- |
| Installer (terminale, scheda del browser, `--help`) | `--ui-lang`; altrimenti `KASAII_LANG`; altrimenti la lingua del sistema (se è una delle cinque); altrimenti l'inglese |
| Registro del server | `KASAII_LANG` all'avvio (o la lingua del sistema) |
| Errori e avvisi degli strumenti, e la riga «Fonte» | intestazioni `X-Kasaii-Lang` o `Accept-Language` di ogni chiamata |
| Interfaccia web | `?lang=`; `postMessage({type: 'kasaii:lang'})` la cambia al volo |
| `mcp.json` | `display_name` e `description` come tabella `{es, en, fr, it, de}` |

Una lingua che non è una delle cinque viene trattata come l'inglese. Le descrizioni degli strumenti lette dal modello restano in inglese, ma indicano in che lingua è lo ZIM.

I testi sono in `src/i18n/{es,en,fr,it,de}.json` (lo spagnolo è il testo di partenza), e `scripts/check_i18n.py` controlla che i cinque abbiano le stesse chiavi e gli stessi segnaposto, che `kasaii.json` abbia le cinque lingue e che i cinque README inizino con la barra delle bandiere; la CI lo esegue su Linux, macOS e Windows.

## Come si avvia

1. Controlla che non ci sia un'altra istanza (blocco su file); una seconda esce con un errore chiaro.
2. Chiude un kiwix-serve rimasto da un avvio precedente.
3. Avvia kiwix-serve **come processo figlio** e attende che risponda.
4. Apre la sua porta: quella precedente se è libera, altrimenti la successiva libera tra 10000 e 11999 (si saltano le porte bloccate dai browser, come la 10080).
5. **Poi** scrive `mcp.json` in modo atomico con la `url` e la `web_url` reali, conservando `enabled` e le chiavi che non conosce.
6. Serve MCP su `/mcp` e l'interfaccia web su `/`, sulla stessa porta.
7. Con SIGTERM (o Ctrl+C) ferma kiwix-serve ed esce. Su Windows, `taskkill /T /F` chiude l'intero albero.

Senza kiwix-serve o senza ZIM si avvia comunque, in **modalità limitata**: l'interfaccia web funziona (per scaricare uno ZIM) e gli strumenti spiegano cosa manca.

Esempio di `mcp.json` dopo l'avvio:

```json
{
  "name": "wikipedia",
  "display_name": {"es": "Wikipedia", "en": "Wikipedia", "fr": "Wikipedia", "it": "Wikipedia", "de": "Wikipedia"},
  "description": {"it": "Wikipedia locale (Kiwix): articoli in Markdown con la fonte, senza connessione a internet", "en": "…", "es": "…", "fr": "…"},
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

## Struttura della cartella

```text
~/IA/MCP/wikipedia/
├── mcp.json                  scritto dal server all'avvio
├── start-mcp-wikipedia.sh    avvio Linux/macOS
├── start-mcp-wikipedia.bat   avvio Windows
├── mcp-wikipedia.env         configurazione
├── .venv/                    ambiente Python
├── bin/kiwix-serve[.exe]     se l'ha scaricato l'installer
├── zim/*.zim                 la Wikipedia scaricata
└── src/                      server, interfaccia web e testi in cinque lingue
```

Nel repository, in più: `kasaii.json` (scheda dello store di KASAII) e `assets/` (icona e screenshot).

## Verifica con KASAII

```sh
kasaii mcp list                         # "managed": true
kasaii mcp start wikipedia              # ✅ MCP … su http://127.0.0.1:<porta>/mcp
tail -f ~/IA/logs/mcp-wikipedia.log     # include il registro di kiwix-serve
kasaii mcp stop wikipedia
pgrep -fa "MCP/wikipedia"               # non deve restare nulla (nemmeno kiwix-serve)
kasaii services list                    # nessun servizio suo
```

Dalla riga di comando, con il server in esecuzione:

```sh
~/IA/MCP/wikipedia/.venv/bin/python ~/IA/MCP/wikipedia/src/wiki.py "Marie Curie"
~/IA/MCP/wikipedia/.venv/bin/python ~/IA/MCP/wikipedia/src/wiki.py --list "relatività"
```

## Disinstallazione

```sh
./install.sh --uninstall              # elimina la cartella, ZIM compresi
./install.sh --uninstall --keep-zim   # conserva gli ZIM (possono occupare decine di GB)
```

## Novità rispetto alla 1.x

- Niente systemd: spariscono `kiwix-wiki.service` e `wikipedia-mcp.service` (l'installer li rimuove); kiwix-serve è figlio del server.
- Multipiattaforma: la ricerca passa da `buscar_wiki.sh` (bash + curl) a Python; installer per Linux, macOS e Windows; kiwix-tools viene scaricato se manca.
- Configurazione in `mcp-wikipedia.env`; il token passa da `mcp.env`/`MCP_TOKEN` a `MCP_WIKIPEDIA_TOKEN`.
- `mcp.json` lo scrive il server con la `url` reale dopo aver aperto la porta, e aggiunge `web_url`.
- Nuova interfaccia web, installer con scheda del browser, cinque lingue e gli strumenti `get_article` e `list_articles` (prima `search_wikipedia`).

## Licenza

mcp-wikipedia è software libero, pubblicato con licenza **GPL-3.0-or-later** (GNU General Public License, versione 3 o successiva). Il testo completo è in [`LICENSE`](LICENSE), e i componenti di terze parti che scarica (kiwix-tools, librerie Python e la stessa Wikipedia) sono elencati in [`THIRD_PARTY.md`](THIRD_PARTY.md) con licenza e origine.

Copyright (C) 2026 maxlinux2000.

Wikipedia è un marchio registrato della Wikimedia Foundation. Questo progetto non è affiliato né approvato dalla Wikimedia Foundation o da Kiwix. Il contenuto degli articoli proviene da Wikipedia, con la sua licenza (CC BY-SA).
