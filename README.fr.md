🇪🇸 [Español](README.md) · 🇬🇧 [English](README.en.md) · 🇫🇷 [Français](README.fr.md) · 🇮🇹 [Italiano](README.it.md) · 🇩🇪 [Deutsch](README.de.md)

# 🌐 mcp-wikipedia pour KASAII

Wikipedia hors ligne pour votre IA locale. Sert les fichiers ZIM de Wikipedia téléchargés via Kiwix pour que le modèle consulte des articles et les reçoive en Markdown propre avec leur source, au lieu d'inventer. Inclut une interface web pour chercher, lire et télécharger Wikipedia dans n'importe quelle langue. Fonctionne sous Linux, macOS et Windows, sans internet.

## Ce qu'il fait

- **Deux outils MCP** pour le modèle : `get_article` (lit un article) et `list_articles` (liste les candidats). Conçus pour les petits modèles locaux : exemples dans les descriptions, pages d'homonymie résolues, tolérance aux arguments imparfaits.
- **Interface web** dans KASAII : chercher et lire des articles, les ajouter au chat, télécharger ou changer de Wikipedia avec une barre de progression.
- **Installateur avec un onglet du navigateur** : questions, étapes et barre de progression du téléchargement (octets téléchargés et restants, vitesse, temps restant).
- **Cinq langues** : français, anglais, espagnol, italien et allemand, selon la langue de KASAII.
- **Respecte le contrat de KASAII** : aucun service en arrière-plan ; KASAII le démarre et l'arrête, et kiwix-serve tourne comme processus enfant.

## Captures d'écran

![Un article dans l'interface web](assets/screenshot-1.png)
*Un article dans l'interface web*

![La configuration initiale : choisir et télécharger Wikipedia](assets/screenshot-2.png)
*La configuration initiale : choisir et télécharger Wikipedia*

![Un article dans KASAII, avec « Ajouter au chat »](assets/screenshot-3.png)
*Un article dans KASAII, avec « Ajouter au chat »*

## Installation depuis la boutique KASAII

KASAII l'installe en un clic grâce à la fiche `kasaii.json` de ce dépôt (`install.sh --home {target} --no-service -y`, ou `install.ps1 -Target {target} -NoService`). Cette installation est légère : seulement le code et les dépendances, en quelques minutes. La Wikipedia se choisit et se télécharge ensuite, lors de la **configuration initiale** : tant qu'il n'y a aucun ZIM (ou que kiwix-serve manque, qu'on peut alors télécharger au même endroit), le serveur annonce `setup_url` dans `mcp.json`, KASAII affiche un onglet ⚙ dans son panneau 📚 et, dès qu'une Wikipedia est téléchargée, le serveur retire `setup_url` et l'interface web normale apparaît.

L'installation depuis la boutique ne demande rien et n'a pas besoin du mot de passe administrateur : elle utilise le Python fourni par KASAII (`KASAII_PYTHON`) et place kiwix-serve dans son propre dossier.

## Installation manuelle (Linux, macOS et Windows)

| Système | Commande |
| --- | --- |
| Linux | `./install.sh` ou `./install-linux.sh` |
| macOS | `./install.sh` ou `./install-macos.sh` |
| Windows | `install-windows.bat` (double-clic ou depuis `cmd`) · `powershell -ExecutionPolicy Bypass -File install.ps1` |

L'installateur **ouvre un onglet dans votre navigateur par défaut** (sur `http://127.0.0.1:10090` ou le port libre suivant) et y pose ses questions : installer, langue et version de Wikipedia. Ensuite, tout se fait seul. L'onglet affiche les étapes, le journal et une barre de progression avec le pourcentage, ce qui est téléchargé et ce qui reste (aussi en octets exacts), la vitesse et le temps restant. Les tâches sans taille connue affichent une barre animée et le temps écoulé, pour montrer que rien n'est bloqué. **Arrêter le téléchargement** laisse un téléchargement partiel qui peut être repris plus tard.

Sans bureau (par exemple via SSH), avec `-y` ou avec `--no-browser`, tout se passe dans le terminal.

```sh
./install.sh --lang fr -y        # Wikipedia en français, version mini, sans questions
./install.sh --zim nopic         # version : mini | nopic | maxi | none
./install.sh --no-download       # pas de ZIM pour l'instant (à télécharger plus tard depuis l'interface web)
./install.sh --ui-lang fr        # messages en français (es, en, fr, it, de)
./install.sh --no-browser        # terminal uniquement
./install.sh --status            # ce qui est installé, et s'il reste un ancien service
./install.sh --service           # SEULEMENT si vous l'utilisez sans KASAII
./install.sh --help              # toutes les options
```

Sous Windows, les mêmes options avec `install-windows.bat`.

L'installateur copie le serveur dans `~/IA/MCP/wikipedia/` (ou `$IA_DIR/MCP/wikipedia/`), crée son environnement Python, obtient kiwix-serve, télécharge la Wikipedia choisie et supprime les services créés par les anciennes versions. Il ne démarre rien : **ouvrez KASAII ou appuyez sur ▶ dans 🧠 → Serveurs MCP**.

## Configuration initiale

La première fois, dans l'onglet ⚙ du panneau 📚 de KASAII (ou dans l'onglet Bibliothèque de l'interface web), vous choisissez la langue et la version de Wikipedia, qui se télécharge avec une barre de progression. Le téléchargement peut être arrêté et repris. S'il manquait kiwix-serve, la même page l'explique et propose de le télécharger. Une fois tout prêt, l'onglet ⚙ disparaît et l'interface web normale reste.

| Version | Contenu |
| --- | --- |
| `mini` | seulement l'introduction de chaque article (la plus petite) |
| `nopic` | articles complets, sans images (recommandée) |
| `maxi` | articles complets avec images (la plus grande) |

La Wikipedia en anglais occupe des dizaines de Go ; les autres langues, bien moins. Avec `mini`, le modèle ne voit que les introductions : pour des questions détaillées, choisissez `nopic`.

Si votre système est dans une langue que KASAII n'a pas (suédois, portugais…), KASAII s'affiche en anglais, mais propose la Wikipedia dans la langue du système.

Le texte de Wikipedia est publié sous licence [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) ; les images de la version `maxi`, sous leur propre licence. La page de configuration le rappelle.

## Outils

| Outil | Dans KASAII | Ce qu'il fait |
| --- | --- | --- |
| `get_article(query?, path?, max_words?)` | `wikipedia__get_article` | Renvoie l'article en Markdown, avec son titre, son `path` et sa source. Un titre exact s'ouvre directement (même sans accents, grâce aux redirections de Wikipedia) ; sinon il cherche et évite les pages d'homonymie. S'il ne trouve qu'une page d'homonymie, il renvoie les articles possibles avec leur `path`. Si le texte est coupé, il indique comment en demander plus. |
| `list_articles(query, limit?)` | `wikipedia__list_articles` | Liste les titres, le `path` et un court extrait, en signalant les pages d'homonymie, sans lire les articles. |

Les noms ne répètent pas « wikipedia » car KASAII ajoute déjà le préfixe `wikipedia__` : un préfixe répété faisait boucler les petits modèles locaux. Les anciens noms (`search_wikipedia`, `wikipedia_list_results`) sont toujours acceptés.

## Prérequis

| Dépendance | Comment l'obtenir |
| --- | --- |
| Systèmes | Linux, macOS et Windows, en x64 et ARM64 (Apple Silicon, Raspberry Pi). |
| Python 3.9 ou ultérieur | Depuis la boutique, celui fourni par KASAII (`KASAII_PYTHON`). À la main : Linux : votre distribution (`python3`, `python3-venv`). macOS : `xcode-select --install`, Homebrew ou python.org. Windows : `winget install -e --id Python.Python.3.12` ou python.org. L'installateur l'explique s'il manque. |
| kiwix-serve (kiwix-tools) | **Téléchargé automatiquement** par l'installateur dans `bin/`. Sous Linux, `sudo apt install kiwix-tools` convient aussi. |
| Espace disque | De quelques centaines de Mo à des dizaines de Go, selon la langue et la version (la taille réelle s'affiche avant le téléchargement). |

## Interface web

Le serveur annonce son adresse dans `mcp.json` → `web_url` à chaque démarrage, et KASAII l'affiche dans son panneau 📚. En dehors de KASAII, ouvrez cette adresse dans un navigateur (elle figure aussi dans le journal).

- **Rechercher** : résultats avec extrait, l'article en Markdown, nombre de mots réglable, **Ouvrir dans Kiwix** et **Ajouter au chat** (en dehors de KASAII, copie dans le presse-papiers).
- **Bibliothèque** : fichiers ZIM installés (utiliser, supprimer, reprendre les téléchargements partiels) et téléchargement d'autres versions ou langues. Le téléchargement continue même si vous fermez la page.
- **État et réglages** : adresses, kiwix-serve, jeton, langue de la Wikipedia et limites de mots.

## Configuration

Tout se trouve dans `mcp-wikipedia.env`, dans le dossier du serveur (une ligne `CLÉ=valeur` par réglage). Les variables d'environnement de même nom sont prioritaires.

| Clé | Par défaut | Usage |
| --- | --- | --- |
| `WIKI_LANG` | la langue de KASAII (ou celle du système, si ce n'est pas l'une des cinq) | Langue de la Wikipedia ; le ZIM le plus récent de cette langue est utilisé |
| `WIKI_ZIM` | (vide) | Fixe un ZIM précis (nom dans `zim/` ou chemin) |
| `WIKI_ZIM_DIR` | `zim/` | Dossier des fichiers ZIM (par exemple un disque externe) |
| `KIWIX_SERVE` | (vide) | Chemin de kiwix-serve s'il n'est pas dans `bin/` |
| `DEFAULT_MAX_WORDS` / `MAX_WORDS_LIMIT` | 1000 / 8000 | Taille des extraits |
| `MCP_WIKIPEDIA_TOKEN` | (vide) | Jeton Bearer facultatif ; `mcp.json` l'annonce avec `token_env` |
| `MCP_PORT` / `KIWIX_PORT` | (vide) | Ports fixes ; vide = automatique (au-dessus de 10000) |
| `KIWIX_TOOLS_VERSION` | (vide) | Fixe la version de kiwix-tools téléchargée (vide = la plus récente). Sa somme de contrôle publiée est toujours exigée (`.sha256`, ou à défaut le `.md5` publié par Kiwix). |
| `MCP_TIMEOUT`, `MCP_CORS_ORIGINS`, `WIKI_ZIM_MIRROR` | 30, cet ordinateur seulement, dumps.wikimedia.org | Avancé |

## Langues

Tout ce que voit l'utilisateur existe en français, anglais, espagnol et italien.

| Partie | Origine de la langue |
| --- | --- |
| Installateur (terminal, onglet du navigateur, `--help`) | `--ui-lang` ; sinon `KASAII_LANG` ; sinon la langue du système (si c'est l'une des cinq) ; sinon l'anglais |
| Journal du serveur | `KASAII_LANG` au démarrage (ou la langue du système) |
| Erreurs et avis des outils, et la ligne « Source » | en-têtes `X-Kasaii-Lang` ou `Accept-Language` de chaque appel |
| Interface web | `?lang=` ; `postMessage({type: 'kasaii:lang'})` la change en direct |
| `mcp.json` | `display_name` et `description` sous forme de table `{es, en, fr, it, de}` |

Une langue qui n'est pas l'une des cinq est traitée comme l'anglais. Les descriptions des outils lues par le modèle restent en anglais, mais elles indiquent la langue du ZIM.

Les textes se trouvent dans `src/i18n/{es,en,fr,it,de}.json` (l'espagnol est le texte source), et `scripts/check_i18n.py` vérifie que les cinq ont les mêmes clés et emplacements, que `kasaii.json` contient les cinq langues et que les cinq README commencent par la barre de drapeaux ; la CI l'exécute sous Linux, macOS et Windows.

## Fonctionnement

1. Vérifie qu'aucune autre instance ne tourne (verrou de fichier) ; une deuxième s'arrête avec une erreur claire.
2. Arrête un kiwix-serve resté d'un démarrage précédent.
3. Démarre kiwix-serve **comme processus enfant** et attend qu'il réponde.
4. Ouvre son port : le précédent s'il est libre, sinon le suivant libre entre 10000 et 11999 (les ports bloqués par les navigateurs, comme le 10080, sont ignorés).
5. **Ensuite** écrit `mcp.json` de façon atomique avec la `url` et la `web_url` réelles, en conservant `enabled` et les clés qu'il ne connaît pas.
6. Sert MCP sur `/mcp` et l'interface web sur `/`, sur le même port.
7. Avec SIGTERM (ou Ctrl+C), il arrête kiwix-serve et se termine. Sous Windows, `taskkill /T /F` termine toute l'arborescence.

Sans kiwix-serve ou sans ZIM, il démarre quand même, en **mode limité** : l'interface web fonctionne (pour télécharger un ZIM) et les outils expliquent ce qui manque.

Exemple de `mcp.json` après démarrage :

```json
{
  "name": "wikipedia",
  "display_name": {"es": "Wikipedia", "en": "Wikipedia", "fr": "Wikipedia", "it": "Wikipedia", "de": "Wikipedia"},
  "description": {"fr": "Wikipedia locale (Kiwix) : articles en Markdown avec leur source, sans connexion internet", "en": "…", "es": "…", "it": "…"},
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

## Structure du dossier

```text
~/IA/MCP/wikipedia/
├── mcp.json                  écrit par le serveur au démarrage
├── start-mcp-wikipedia.sh    lanceur Linux/macOS
├── start-mcp-wikipedia.bat   lanceur Windows
├── mcp-wikipedia.env         configuration
├── .venv/                    environnement Python
├── bin/kiwix-serve[.exe]     si l'installateur l'a téléchargé
├── zim/*.zim                 la Wikipedia téléchargée
└── src/                      serveur, interface web et textes en cinq langues
```

Dans le dépôt, en plus : `kasaii.json` (fiche de la boutique KASAII) et `assets/` (icône et captures).

## Vérification avec KASAII

```sh
kasaii mcp list                         # "managed": true
kasaii mcp start wikipedia              # ✅ MCP … sur http://127.0.0.1:<port>/mcp
tail -f ~/IA/logs/mcp-wikipedia.log     # inclut le journal de kiwix-serve
kasaii mcp stop wikipedia
pgrep -fa "MCP/wikipedia"               # il ne doit rien rester (pas même kiwix-serve)
kasaii services list                    # aucun service à lui
```

En ligne de commande, avec le serveur lancé :

```sh
~/IA/MCP/wikipedia/.venv/bin/python ~/IA/MCP/wikipedia/src/wiki.py "Marie Curie"
~/IA/MCP/wikipedia/.venv/bin/python ~/IA/MCP/wikipedia/src/wiki.py --list "relativité"
```

## Désinstallation

```sh
./install.sh --uninstall              # supprime le dossier, ZIM compris
./install.sh --uninstall --keep-zim   # conserve les ZIM (ils peuvent occuper des dizaines de Go)
```

## Changements depuis la 1.x

- Plus de systemd : `kiwix-wiki.service` et `wikipedia-mcp.service` disparaissent (l'installateur les supprime) ; kiwix-serve est un enfant du serveur.
- Multiplateforme : la recherche passe de `buscar_wiki.sh` (bash + curl) à Python ; installateurs pour Linux, macOS et Windows ; kiwix-tools est téléchargé s'il manque.
- Configuration dans `mcp-wikipedia.env` ; le jeton passe de `mcp.env`/`MCP_TOKEN` à `MCP_WIKIPEDIA_TOKEN`.
- `mcp.json` est écrit par le serveur avec la `url` réelle après l'ouverture du port, et ajoute `web_url`.
- Nouvelle interface web, installateur avec onglet du navigateur, cinq langues, et les outils `get_article` et `list_articles` (anciennement `search_wikipedia`).

## Licence

mcp-wikipedia est un logiciel libre, publié sous licence **GPL-3.0-or-later** (GNU General Public License, version 3 ou ultérieure). Le texte complet se trouve dans [`LICENSE`](LICENSE), et les composants tiers téléchargés (kiwix-tools, bibliothèques Python et Wikipedia elle-même) sont listés dans [`THIRD_PARTY.md`](THIRD_PARTY.md) avec leur licence et leur origine.

Copyright (C) 2026 maxlinux2000.

Wikipedia est une marque déposée de la Wikimedia Foundation. Ce projet n'est ni affilié ni approuvé par la Wikimedia Foundation ou Kiwix. Le contenu des articles provient de Wikipedia, sous sa propre licence (CC BY-SA).
