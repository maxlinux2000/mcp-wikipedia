#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
# install-macos.sh — instala mcp-wikipedia para KASAII en macOS (Apple Silicon o Intel).
#   ./install-macos.sh                 (pregunta qué Wikipedia descargar)
#   ./install-macos.sh --lang es -y    (Wikipedia en español, versión mini, sin preguntas)
#   ./install-macos.sh --help          (todas las opciones)
# Mensajes: KASAII_LANG (es, en, fr, it, de), si no el idioma del sistema, si no inglés.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
SYS_LANG=${KASAII_LANG:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}
[ -n "$SYS_LANG" ] || SYS_LANG=$(defaults read -g AppleLocale 2>/dev/null || true)
case "$SYS_LANG" in
  es*) L=es ;; fr*) L=fr ;; it*) L=it ;; de*) L=de ;; *) L=en ;;
esac

# Python 3.9+: el de python.org, Homebrew o las Command Line Tools de Xcode
# KASAII_PYTHON: el Python que da KASAII (en la app de macOS puede no haber python3 en el sistema)
PY=${KASAII_PYTHON:-${PYTHON:-}}
if [ -z "$PY" ]; then
  for c in /opt/homebrew/bin/python3 /usr/local/bin/python3 python3 /usr/bin/python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then
      PY=$c; break
    fi
  done
fi
if [ -z "$PY" ]; then
  case "$L" in
    es) echo "❌ Falta Python 3.9 o posterior. Opciones:" ;;
    fr) echo "❌ Python 3.9 ou ultérieur manque. Options :" ;;
    it) echo "❌ Manca Python 3.9 o successivo. Opzioni:" ;;
    de) echo "❌ Python 3.9 oder neuer fehlt. Möglichkeiten:" ;;
    *)  echo "❌ Python 3.9 or later is missing. Options:" ;;
  esac
  echo "   xcode-select --install"
  echo "   brew install python"
  echo "   https://www.python.org/downloads/macos/"
  exit 1
fi
# Quita la marca de cuarentena por si la carpeta se descargó con el navegador
xattr -dr com.apple.quarantine "$HERE" 2>/dev/null || true
exec "$PY" "$HERE/install.py" "$@"
#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
# install-macos.sh — instala mcp-wikipedia para KASAII en macOS (Apple Silicon o Intel).
#   ./install-macos.sh                 (pregunta qué Wikipedia descargar)
#   ./install-macos.sh --lang es -y    (Wikipedia en español, versión mini, sin preguntas)
#   ./install-macos.sh --help          (todas las opciones)
# Mensajes: KASAII_LANG (es, en, fr, it, de), si no el idioma del sistema, si no inglés.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
SYS_LANG=${KASAII_LANG:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}
[ -n "$SYS_LANG" ] || SYS_LANG=$(defaults read -g AppleLocale 2>/dev/null || true)
case "$SYS_LANG" in
  es*) L=es ;; fr*) L=fr ;; it*) L=it ;; de*) L=de ;; *) L=en ;;
esac

# Python 3.9+: el de python.org, Homebrew o las Command Line Tools de Xcode
# KASAII_PYTHON: el Python que da KASAII (en la app de macOS puede no haber python3 en el sistema)
PY=${KASAII_PYTHON:-${PYTHON:-}}
if [ -z "$PY" ]; then
  for c in /opt/homebrew/bin/python3 /usr/local/bin/python3 python3 /usr/bin/python3; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then
      PY=$c; break
    fi
  done
fi
if [ -z "$PY" ]; then
  case "$L" in
    es) echo "❌ Falta Python 3.9 o posterior. Opciones:" ;;
    fr) echo "❌ Python 3.9 ou ultérieur manque. Options :" ;;
    it) echo "❌ Manca Python 3.9 o successivo. Opzioni:" ;;
    de) echo "❌ Python 3.9 oder neuer fehlt. Möglichkeiten:" ;;
    *)  echo "❌ Python 3.9 or later is missing. Options:" ;;
  esac
  echo "   xcode-select --install"
  echo "   brew install python"
  echo "   https://www.python.org/downloads/macos/"
  exit 1
fi
# Quita la marca de cuarentena por si la carpeta se descargó con el navegador
xattr -dr com.apple.quarantine "$HERE" 2>/dev/null || true
exec "$PY" "$HERE/install.py" "$@"
