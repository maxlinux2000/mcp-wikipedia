#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
# start-mcp-wikipedia.sh: arranca el servidor en primer plano (KASAII lo lanza y lo para).
# kiwix-serve lo arranca el propio servidor como hijo suyo, así muere con él.
cd "$(dirname "$0")" || exit 1
if [ ! -x ./.venv/bin/python ]; then
  case "${KASAII_LANG:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in
    es*) echo "❌ Falta .venv en $(pwd). Ejecuta el instalador." >&2 ;;
    fr*) echo "❌ .venv manquant dans $(pwd). Lancez l'installateur." >&2 ;;
    it*) echo "❌ Manca .venv in $(pwd). Esegui l'installer." >&2 ;;
    de*) echo "❌ .venv fehlt in $(pwd). Starte das Installationsprogramm." >&2 ;;
    *)   echo "❌ .venv is missing in $(pwd). Run the installer." >&2 ;;
  esac
  exit 1
fi
# rutas absolutas: así `pgrep -fa "MCP/wikipedia"` encuentra el proceso
exec "$PWD/.venv/bin/python" -X utf8 "$PWD/src/server.py" "$@"
#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
# start-mcp-wikipedia.sh: arranca el servidor en primer plano (KASAII lo lanza y lo para).
# kiwix-serve lo arranca el propio servidor como hijo suyo, así muere con él.
cd "$(dirname "$0")" || exit 1
if [ ! -x ./.venv/bin/python ]; then
  case "${KASAII_LANG:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in
    es*) echo "❌ Falta .venv en $(pwd). Ejecuta el instalador." >&2 ;;
    fr*) echo "❌ .venv manquant dans $(pwd). Lancez l'installateur." >&2 ;;
    it*) echo "❌ Manca .venv in $(pwd). Esegui l'installer." >&2 ;;
    de*) echo "❌ .venv fehlt in $(pwd). Starte das Installationsprogramm." >&2 ;;
    *)   echo "❌ .venv is missing in $(pwd). Run the installer." >&2 ;;
  esac
  exit 1
fi
# rutas absolutas: así `pgrep -fa "MCP/wikipedia"` encuentra el proceso
exec "$PWD/.venv/bin/python" -X utf8 "$PWD/src/server.py" "$@"
