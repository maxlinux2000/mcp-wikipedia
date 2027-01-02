🇪🇸 [Español](README.md) · 🇬🇧 [English](README.en.md) · 🇫🇷 [Français](README.fr.md) · 🇮🇹 [Italiano](README.it.md) · 🇩🇪 [Deutsch](README.de.md)

# 🌐 mcp-wikipedia para KASAII

Wikipedia sin conexión para tu IA local. Sirve los ficheros ZIM de Wikipedia descargados mediante Kiwix para que el modelo consulte artículos y los reciba en Markdown limpio con su fuente, en lugar de inventar. Incluye una interfaz web para buscar, leer y descargar Wikipedia en cualquier idioma. Funciona en Linux, macOS y Windows, sin internet.

## Qué hace

- **Dos herramientas MCP** para el modelo: `get_article` (lee un artículo) y `list_articles` (lista candidatos). Pensadas para modelos locales pequeños: ejemplos en las descripciones, resuelven las páginas de desambiguación y toleran argumentos imperfectos.
- **Interfaz web** dentro de KASAII: buscar y leer artículos, añadirlos al chat, y descargar o cambiar de Wikipedia con barra de progreso.
- **Instalador con pestaña del navegador**: preguntas, pasos y una barra de progreso de la descarga (bytes descargados y que faltan, velocidad, tiempo restante).
- **Cinco idiomas**: español, inglés, francés, italiano y alemán, según el idioma de KASAII.
- **Cumple el contrato de KASAII**: sin servicios en segundo plano; KASAII lo arranca y lo para, y kiwix-serve funciona como proceso hijo suyo.

## Capturas

![Un artículo en la interfaz web](assets/screenshot-1.png)
*Un artículo en la interfaz web*

![La configuración inicial: elegir y descargar la Wikipedia](assets/screenshot-2.png)
*La configuración inicial: elegir y descargar la Wikipedia*

![Un artículo dentro de KASAII, con «Añadir al chat»](assets/screenshot-3.png)
*Un artículo dentro de KASAII, con «Añadir al chat»*

## Instalación desde la tienda de KASAII

KASAII lo instala con un botón gracias a la ficha `kasaii.json` de este repositorio (`install.sh --home {target} --no-service -y`, o `install.ps1 -Target {target} -NoService`). Esa instalación es ligera: solo código y dependencias, en pocos minutos. La Wikipedia se elige y se descarga después, en la **configuración inicial**: mientras no hay ningún ZIM (o falta kiwix-serve, que entonces se puede descargar ahí mismo), el servidor anuncia `setup_url` en `mcp.json`, KASAII muestra una pestaña ⚙ en su panel 📚 y, en cuanto se descarga una Wikipedia, el servidor quita `setup_url` y aparece la interfaz web normal.

La instalación desde la tienda no pide nada ni necesita contraseña de administrador: usa el Python que le da KASAII (`KASAII_PYTHON`) y deja kiwix-serve en su propia carpeta.

## Instalación a mano (Linux, macOS y Windows)

| Sistema | Orden |
| --- | --- |
| Linux | `./install.sh` o `./install-linux.sh` |
| macOS | `./install.sh` o `./install-macos.sh` |
| Windows | `install-windows.bat` (doble clic o desde `cmd`) · `powershell -ExecutionPolicy Bypass -File install.ps1` |

El instalador **abre una pestaña en tu navegador por defecto** (en `http://127.0.0.1:10090` o el siguiente puerto libre) y hace allí las preguntas: instalar, idioma y versión de Wikipedia. Después todo va solo. La pestaña muestra los pasos, el registro y una barra de progreso con el porcentaje, lo descargado y lo que falta (también en bytes exactos), la velocidad y el tiempo restante. Las tareas sin tamaño conocido muestran una barra animada y el tiempo transcurrido, para que se vea que no se ha colgado. **Parar descarga** deja la descarga a medias para reanudarla luego.

Sin escritorio (por ejemplo, por SSH), con `-y` o con `--no-browser`, todo va por la terminal.

```sh
./install.sh --lang es -y        # Wikipedia en español, versión mini, sin preguntas
./install.sh --zim nopic         # versión: mini | nopic | maxi | none
./install.sh --no-download       # sin ZIM por ahora (se descarga luego desde la interfaz web)
./install.sh --ui-lang fr        # mensajes en francés (es, en, fr, it, de)
./install.sh --no-browser        # solo terminal
./install.sh --status            # qué hay instalado y si queda algún servicio antiguo
./install.sh --service           # SOLO si lo usas sin KASAII
./install.sh --help              # todas las opciones
```

En Windows, las mismas opciones con `install-windows.bat`.

El instalador copia el servidor a `~/IA/MCP/wikipedia/` (o `$IA_DIR/MCP/wikipedia/`), crea su entorno de Python, consigue kiwix-serve, descarga la Wikipedia elegida y quita los servicios que crearon versiones anteriores. No arranca nada: **abre KASAII o pulsa ▶ en 🧠 → Servidores MCP**.

## Configuración inicial

La primera vez, en la pestaña ⚙ del panel 📚 de KASAII (o en la pestaña Biblioteca de la interfaz web), eliges el idioma y la versión de la Wikipedia y se descarga con barra de progreso. La descarga se puede parar y reanudar. Si faltara kiwix-serve, la misma página lo explica y ofrece descargarlo. En cuanto todo está listo, la pestaña ⚙ desaparece y queda la interfaz web normal.

| Versión | Contenido |
| --- | --- |
| `mini` | solo la introducción de cada artículo (la más pequeña) |
| `nopic` | artículos completos, sin imágenes (recomendada) |
| `maxi` | artículos completos con imágenes (la más grande) |

La Wikipedia en inglés ocupa decenas de GB; otros idiomas, bastante menos. Con `mini` el modelo solo ve las introducciones, así que para preguntas de detalle conviene `nopic`.

Si el sistema está en un idioma que KASAII no tiene (sueco, portugués…), KASAII se ve en inglés, pero propone la Wikipedia en el idioma del sistema.

El texto de Wikipedia se publica con licencia [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); las imágenes de la versión `maxi`, con la licencia de cada una. La página de configuración lo recuerda.

## Herramientas

| Herramienta | En KASAII | Qué hace |
| --- | --- | --- |
| `get_article(query?, path?, max_words?)` | `wikipedia__get_article` | Devuelve el artículo en Markdown, con su título, su `path` y la fuente. Un título exacto se abre directamente (también sin tildes, gracias a las redirecciones de Wikipedia); si no, busca y evita las páginas de desambiguación. Si solo encuentra una desambiguación, devuelve los artículos posibles con su `path`. Si el texto se corta, dice cómo pedir más. |
| `list_articles(query, limit?)` | `wikipedia__list_articles` | Lista títulos, `path` y un extracto corto, marcando las desambiguaciones, sin leer los artículos. |

Los nombres no repiten «wikipedia» porque KASAII ya antepone el prefijo `wikipedia__`: un prefijo repetido hacía entrar en bucle a los modelos locales pequeños. Los nombres antiguos (`search_wikipedia`, `wikipedia_list_results`) se siguen aceptando.

## Requisitos

| Dependencia | Cómo conseguirla |
| --- | --- |
| Sistemas | Linux, macOS y Windows, en x64 y ARM64 (Apple Silicon, Raspberry Pi). |
| Python 3.9 o posterior | Desde la tienda, el que da KASAII (`KASAII_PYTHON`). A mano: Linux: tu distribución (`python3`, `python3-venv`). macOS: `xcode-select --install`, Homebrew o python.org. Windows: `winget install -e --id Python.Python.3.12` o python.org. El instalador lo explica si falta. |
| kiwix-serve (kiwix-tools) | **Lo descarga el instalador** en `bin/`. En Linux también vale `sudo apt install kiwix-tools`. |
| Espacio en disco | De unos cientos de MB a decenas de GB, según el idioma y la versión (se muestra el tamaño real antes de descargar). |

## Interfaz web

El servidor anuncia su dirección en `mcp.json` → `web_url` cada vez que arranca, y KASAII la muestra en su panel 📚. Fuera de KASAII, abre esa dirección en el navegador (también sale en el registro).

- **Buscar**: resultados con extracto, el artículo en Markdown, número de palabras ajustable, **Abrir en Kiwix** y **Añadir al chat** (fuera de KASAII, copia al portapapeles).
- **Biblioteca**: ficheros ZIM instalados (usar, borrar, reanudar descargas a medias) y descarga de otras versiones o idiomas. La descarga sigue aunque cierres la página.
- **Estado y ajustes**: direcciones, kiwix-serve, token, idioma de la Wikipedia y límites de palabras.

## Configuración

Todo está en `mcp-wikipedia.env`, dentro de la carpeta del servidor (una línea `CLAVE=valor` por ajuste). Las variables de entorno con el mismo nombre tienen prioridad.

| Clave | Por defecto | Uso |
| --- | --- | --- |
| `WIKI_LANG` | el idioma de KASAII (o el del sistema, si no es uno de los cinco) | Idioma de la Wikipedia; se usa el ZIM más reciente de ese idioma |
| `WIKI_ZIM` | (vacío) | Fija un ZIM concreto (nombre en `zim/` o ruta) |
| `WIKI_ZIM_DIR` | `zim/` | Carpeta de los ZIM (por ejemplo, un disco externo) |
| `KIWIX_SERVE` | (vacío) | Ruta de kiwix-serve si no está en `bin/` |
| `DEFAULT_MAX_WORDS` / `MAX_WORDS_LIMIT` | 1000 / 8000 | Tamaño de los extractos |
| `MCP_WIKIPEDIA_TOKEN` | (vacío) | Token Bearer opcional; `mcp.json` lo anuncia con `token_env` |
| `MCP_PORT` / `KIWIX_PORT` | (vacío) | Puertos fijos; vacío = automático (por encima de 10000) |
| `KIWIX_TOOLS_VERSION` | (vacío) | Fija la versión de kiwix-tools que se descarga (vacío = la más reciente). Siempre se exige su suma de comprobación publicada (`.sha256` o, si no hay, el `.md5` que publica Kiwix). |
| `MCP_TIMEOUT`, `MCP_CORS_ORIGINS`, `WIKI_ZIM_MIRROR` | 30, solo este equipo, dumps.wikimedia.org | Avanzado |

## Idiomas

Todo lo que ve el usuario está en español, inglés, francés e italiano.

| Parte | De dónde sale el idioma |
| --- | --- |
| Instalador (terminal, pestaña del navegador, `--help`) | `--ui-lang`; si no, `KASAII_LANG`; si no, el idioma del sistema (si es uno de los cinco); si no, inglés |
| Registro del servidor | `KASAII_LANG` al arrancar (o el idioma del sistema) |
| Errores y avisos de las herramientas, y la línea «Fuente» | cabeceras `X-Kasaii-Lang` o `Accept-Language` de cada llamada |
| Interfaz web | `?lang=`; `postMessage({type: 'kasaii:lang'})` lo cambia en vivo |
| `mcp.json` | `display_name` y `description` como tabla `{es, en, fr, it, de}` |

Un idioma que no es uno de los cinco se trata como inglés. Las descripciones de las herramientas que lee el modelo siguen en inglés, pero indican en qué idioma está el ZIM.

Los textos están en `src/i18n/{es,en,fr,it,de}.json` (el español es el texto de partida) y `scripts/check_i18n.py` comprueba que los cinco tienen las mismas claves y huecos, que `kasaii.json` tiene los cinco idiomas y que los cinco README empiezan por la barra de banderas; lo ejecuta el CI en Linux, macOS y Windows.

## Cómo arranca

1. Comprueba que no hay otra instancia (bloqueo de fichero); una segunda sale con un error claro.
2. Termina un kiwix-serve que haya quedado de un arranque anterior.
3. Arranca kiwix-serve **como proceso hijo** y espera a que responda.
4. Abre su puerto: el de la vez anterior si está libre; si no, el siguiente libre entre 10000 y 11999 (se saltan los puertos que bloquean los navegadores, como el 10080).
5. **Después** escribe `mcp.json` de forma atómica con la `url` y la `web_url` reales, conservando `enabled` y las claves que no conoce.
6. Sirve MCP en `/mcp` y la interfaz web en `/`, en el mismo puerto.
7. Con SIGTERM (o Ctrl+C) para kiwix-serve y sale. En Windows, `taskkill /T /F` termina el árbol entero.

Sin kiwix-serve o sin ningún ZIM arranca igualmente, en **modo limitado**: la interfaz web funciona (para descargar un ZIM) y las herramientas explican qué falta.

`mcp.json` de ejemplo tras arrancar:

```json
{
  "name": "wikipedia",
  "display_name": {"es": "Wikipedia", "en": "Wikipedia", "fr": "Wikipedia", "it": "Wikipedia", "de": "Wikipedia"},
  "description": {"es": "Wikipedia local (Kiwix): artículos en Markdown con su fuente, sin conexión a internet", "en": "…", "fr": "…", "it": "…", "de": "…"},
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

## Estructura de la carpeta

```text
~/IA/MCP/wikipedia/
├── mcp.json                  lo escribe el servidor al arrancar
├── start-mcp-wikipedia.sh    lanzador Linux/macOS
├── start-mcp-wikipedia.bat   lanzador Windows
├── mcp-wikipedia.env         configuración
├── .venv/                    entorno de Python
├── bin/kiwix-serve[.exe]     si lo descargó el instalador
├── zim/*.zim                 la Wikipedia descargada
└── src/                      servidor, interfaz web y textos en cinco idiomas
```

En el repositorio, además: `kasaii.json` (ficha de la tienda de KASAII) y `assets/` (icono y capturas).

## Comprobación con KASAII

```sh
kasaii mcp list                         # "managed": true
kasaii mcp start wikipedia              # ✅ MCP … en http://127.0.0.1:<puerto>/mcp
tail -f ~/IA/logs/mcp-wikipedia.log     # incluye el registro de kiwix-serve
kasaii mcp stop wikipedia
pgrep -fa "MCP/wikipedia"               # no debe quedar nada (ni kiwix-serve)
kasaii services list                    # ningún servicio suyo
```

Desde la línea de órdenes, con el servidor en marcha:

```sh
~/IA/MCP/wikipedia/.venv/bin/python ~/IA/MCP/wikipedia/src/wiki.py "Marie Curie"
~/IA/MCP/wikipedia/.venv/bin/python ~/IA/MCP/wikipedia/src/wiki.py --list "relatividad"
```

## Desinstalación

```sh
./install.sh --uninstall              # borra la carpeta, incluidos los ZIM
./install.sh --uninstall --keep-zim   # conserva los ZIM (pueden ocupar decenas de GB)
```

## Cambios respecto a la 1.x

- Sin systemd: desaparecen `kiwix-wiki.service` y `wikipedia-mcp.service` (el instalador los quita); kiwix-serve es hijo del servidor.
- Multiplataforma: la búsqueda pasa de `buscar_wiki.sh` (bash + curl) a Python; instaladores para Linux, macOS y Windows; kiwix-tools se descarga si falta.
- Configuración en `mcp-wikipedia.env`; el token pasa de `mcp.env`/`MCP_TOKEN` a `MCP_WIKIPEDIA_TOKEN`.
- `mcp.json` lo escribe el servidor con la `url` real tras abrir el puerto, y añade `web_url`.
- Interfaz web nueva, instalador con pestaña del navegador, cinco idiomas y las herramientas `get_article` y `list_articles` (antes `search_wikipedia`).

## Licencia

mcp-wikipedia es software libre: se publica con licencia **GPL-3.0-or-later** (GNU General Public License, versión 3 o posterior). El texto completo está en [`LICENSE`](LICENSE), y los componentes de terceros que se descargan (kiwix-tools, librerías de Python y la propia Wikipedia) están en [`THIRD_PARTY.md`](THIRD_PARTY.md) con su licencia y su origen.

Copyright (C) 2026 maxlinux2000.

Wikipedia es una marca registrada de la Fundación Wikimedia. Este proyecto no está afiliado ni respaldado por la Fundación Wikimedia ni por Kiwix. El contenido de los artículos procede de Wikipedia, con su propia licencia (CC BY-SA).
