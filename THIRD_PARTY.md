# Componentes de terceros · Third-party components

mcp-wikipedia se publica con licencia GPL-3.0-or-later (ver `LICENSE`). Este repositorio no incluye código ni binarios de terceros: todo lo que aparece abajo se descarga desde su origen oficial durante la instalación o la configuración inicial.

mcp-wikipedia is released under GPL-3.0-or-later (see `LICENSE`). This repository contains no third-party code or binaries: everything listed below is downloaded from its official source during installation or first-time setup.

## Programas · Programs

| Componente | Licencia | Origen | Cuándo se descarga |
| --- | --- | --- | --- |
| kiwix-tools (kiwix-serve) | GPL-3.0-or-later | https://download.kiwix.org/release/kiwix-tools/ (proyecto: https://github.com/kiwix/kiwix-tools) | Instalación o configuración inicial, en `bin/`, comprobando su suma publicada (`.sha256` o `.md5`) |

## Librerías de Python · Python libraries

Se instalan con `pip` en el entorno propio del servidor (`.venv`), desde PyPI.

| Librería | Licencia | Origen |
| --- | --- | --- |
| FastAPI | MIT | https://pypi.org/project/fastapi/ |
| Starlette (dependencia de FastAPI) | BSD-3-Clause | https://pypi.org/project/starlette/ |
| Pydantic (dependencia de FastAPI) | MIT | https://pypi.org/project/pydantic/ |
| Uvicorn | BSD-3-Clause | https://pypi.org/project/uvicorn/ |
| Beautiful Soup 4 | MIT | https://pypi.org/project/beautifulsoup4/ |
| psutil | BSD-3-Clause | https://pypi.org/project/psutil/ |

## Datos · Data

| Datos | Licencia | Origen | Cuándo se descarga |
| --- | --- | --- | --- |
| Texto de los artículos de Wikipedia (ficheros ZIM) | CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/) | https://dumps.wikimedia.org/other/kiwix/zim/wikipedia/ (ZIM elaborados por Kiwix / openZIM) | Configuración inicial o pestaña Biblioteca, elegidos por el usuario |
| Imágenes de la versión `maxi` | La de cada imagen (normalmente CC BY-SA o dominio público) | Igual que arriba | Solo si se elige la versión `maxi` |

La licencia de Wikipedia se indica también en la página de configuración y en la pestaña Biblioteca. Wikipedia es una marca registrada de la Wikimedia Foundation; este proyecto no está afiliado a ella ni a Kiwix.

The Wikipedia licence is also shown on the setup page and in the Library tab. Wikipedia is a registered trademark of the Wikimedia Foundation; this project is not affiliated with it or with Kiwix.

## Recursos propios · Own assets

`assets/icon.svg`, `src/webui/icon.svg` y las capturas de `assets/` son obra propia del proyecto (GPL-3.0-or-later). Las capturas muestran artículos de demostración redactados para el proyecto.
