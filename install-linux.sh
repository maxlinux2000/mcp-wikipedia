#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
# install-linux.sh — instala mcp-wikipedia para KASAII en Linux.
#   ./install-linux.sh                 (pregunta qué Wikipedia descargar)
#   ./install-linux.sh --lang es -y    (Wikipedia en español, versión mini, sin preguntas)
#   ./install-linux.sh --help          (todas las opciones)
# Mensajes: KASAII_LANG (es, en, fr, it, de), si no el idioma del sistema, si no inglés.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
# KASAII_PYTHON: el Python que da KASAII (en sus versiones empaquetadas puede no haber python3 en el sistema)
PY=${KASAII_PYTHON:-${PYTHON:-python3}}
case "${KASAII_LANG:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in
  es*) L=es ;; fr*) L=fr ;; it*) L=it ;; de*) L=de ;; *) L=en ;;
esac
msg() {  # msg <es> <en> <fr> <it> <de>
  case "$L" in es) echo "$1" ;; fr) echo "$3" ;; it) echo "$4" ;; de) echo "$5" ;; *) echo "$2" ;; esac
}

if ! command -v "$PY" >/dev/null 2>&1; then
  msg "❌ Falta python3. Debian/Ubuntu: sudo apt install python3 python3-venv" \
      "❌ python3 is missing. Debian/Ubuntu: sudo apt install python3 python3-venv" \
      "❌ python3 manque. Debian/Ubuntu : sudo apt install python3 python3-venv" \
      "❌ Manca python3. Debian/Ubuntu: sudo apt install python3 python3-venv" \
      "❌ python3 fehlt. Debian/Ubuntu: sudo apt install python3 python3-venv"
  exit 1
fi
if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)'; then
  msg "❌ Hace falta Python 3.9 o posterior." "❌ Python 3.9 or later is required." \
      "❌ Python 3.9 ou ultérieur est nécessaire." "❌ Serve Python 3.9 o successivo." \
      "❌ Python 3.9 oder neuer wird benötigt."
  exit 1
fi
if ! "$PY" -c 'import venv, ensurepip' >/dev/null 2>&1; then
  msg "⚠️  Falta el módulo venv de Python." "⚠️  The Python venv module is missing." \
      "⚠️  Le module venv de Python manque." "⚠️  Manca il modulo venv di Python." \
      "⚠️  Das Python-Modul venv fehlt."
  if command -v apt-get >/dev/null 2>&1 && [ -t 0 ] && [ -z "$KASAII" ]; then
    printf "%s " "$(msg '¿Instalar python3-venv con sudo apt-get? [s/N]' 'Install python3-venv with sudo apt-get? [y/N]' 'Installer python3-venv avec sudo apt-get ? [o/N]' 'Installare python3-venv con sudo apt-get? [s/N]' 'python3-venv mit sudo apt-get installieren? [j/N]')"
    read -r a
    case "$a" in
      [sSyYoOjJ]*) sudo apt-get install -y python3-venv ;;
      *) echo "sudo apt install python3-venv"; exit 1 ;;
    esac
  else
    msg "Instálalo con: sudo apt install python3-venv" "Install it with: sudo apt install python3-venv" \
        "Installez-le avec : sudo apt install python3-venv" "Installalo con: sudo apt install python3-venv" \
        "Installiere es mit: sudo apt install python3-venv"
    exit 1
  fi
fi
exec "$PY" "$HERE/install.py" "$@"
#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
# install-linux.sh — instala mcp-wikipedia para KASAII en Linux.
#   ./install-linux.sh                 (pregunta qué Wikipedia descargar)
#   ./install-linux.sh --lang es -y    (Wikipedia en español, versión mini, sin preguntas)
#   ./install-linux.sh --help          (todas las opciones)
# Mensajes: KASAII_LANG (es, en, fr, it, de), si no el idioma del sistema, si no inglés.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
# KASAII_PYTHON: el Python que da KASAII (en sus versiones empaquetadas puede no haber python3 en el sistema)
PY=${KASAII_PYTHON:-${PYTHON:-python3}}
case "${KASAII_LANG:-${LC_ALL:-${LC_MESSAGES:-$LANG}}}" in
  es*) L=es ;; fr*) L=fr ;; it*) L=it ;; de*) L=de ;; *) L=en ;;
esac
msg() {  # msg <es> <en> <fr> <it> <de>
  case "$L" in es) echo "$1" ;; fr) echo "$3" ;; it) echo "$4" ;; de) echo "$5" ;; *) echo "$2" ;; esac
}

if ! command -v "$PY" >/dev/null 2>&1; then
  msg "❌ Falta python3. Debian/Ubuntu: sudo apt install python3 python3-venv" \
      "❌ python3 is missing. Debian/Ubuntu: sudo apt install python3 python3-venv" \
      "❌ python3 manque. Debian/Ubuntu : sudo apt install python3 python3-venv" \
      "❌ Manca python3. Debian/Ubuntu: sudo apt install python3 python3-venv" \
      "❌ python3 fehlt. Debian/Ubuntu: sudo apt install python3 python3-venv"
  exit 1
fi
if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)'; then
  msg "❌ Hace falta Python 3.9 o posterior." "❌ Python 3.9 or later is required." \
      "❌ Python 3.9 ou ultérieur est nécessaire." "❌ Serve Python 3.9 o successivo." \
      "❌ Python 3.9 oder neuer wird benötigt."
  exit 1
fi
if ! "$PY" -c 'import venv, ensurepip' >/dev/null 2>&1; then
  msg "⚠️  Falta el módulo venv de Python." "⚠️  The Python venv module is missing." \
      "⚠️  Le module venv de Python manque." "⚠️  Manca il modulo venv di Python." \
      "⚠️  Das Python-Modul venv fehlt."
  if command -v apt-get >/dev/null 2>&1 && [ -t 0 ] && [ -z "$KASAII" ]; then
    printf "%s " "$(msg '¿Instalar python3-venv con sudo apt-get? [s/N]' 'Install python3-venv with sudo apt-get? [y/N]' 'Installer python3-venv avec sudo apt-get ? [o/N]' 'Installare python3-venv con sudo apt-get? [s/N]' 'python3-venv mit sudo apt-get installieren? [j/N]')"
    read -r a
    case "$a" in
      [sSyYoOjJ]*) sudo apt-get install -y python3-venv ;;
      *) echo "sudo apt install python3-venv"; exit 1 ;;
    esac
  else
    msg "Instálalo con: sudo apt install python3-venv" "Install it with: sudo apt install python3-venv" \
        "Installez-le avec : sudo apt install python3-venv" "Installalo con: sudo apt install python3-venv" \
        "Installiere es mit: sudo apt install python3-venv"
    exit 1
  fi
fi
exec "$PY" "$HERE/install.py" "$@"
