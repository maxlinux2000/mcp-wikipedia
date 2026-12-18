#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
# install.sh — elige el instalador según el sistema (Linux o macOS). En Windows: install-windows.bat
HERE=$(cd "$(dirname "$0")" && pwd)
case "$(uname -s)" in
  Darwin) exec /bin/sh "$HERE/install-macos.sh" "$@" ;;
  Linux)  exec /bin/sh "$HERE/install-linux.sh" "$@" ;;
  MINGW*|MSYS*|CYGWIN*) exec cmd //c "$(cygpath -w "$HERE/install-windows.bat")" "$@" ;;
  *) echo "❌ $(uname -s): Linux / macOS / Windows"; exit 1 ;;
esac
