@echo off
rem SPDX-License-Identifier: GPL-3.0-or-later
rem Copyright (C) 2026 maxlinux2000
rem start-mcp-wikipedia.bat: arranca el servidor en primer plano (KASAII lo lanza y lo para).
rem kiwix-serve lo arranca el propio servidor como hijo suyo, asi muere con el.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  if /i "%KASAII_LANG%"=="es" (echo Falta .venv en %~dp0. Ejecuta install-windows.bat 1>&2
  ) else if /i "%KASAII_LANG%"=="fr" (echo .venv manquant dans %~dp0. Lancez install-windows.bat 1>&2
  ) else if /i "%KASAII_LANG%"=="it" (echo Manca .venv in %~dp0. Esegui install-windows.bat 1>&2
  ) else if /i "%KASAII_LANG%"=="de" (echo .venv fehlt in %~dp0. Starte install-windows.bat 1>&2
  ) else (echo .venv is missing in %~dp0. Run install-windows.bat 1>&2)
  exit /b 1
)
"%~dp0.venv\Scripts\python.exe" -X utf8 "%~dp0src\server.py" %*
@echo off
rem SPDX-License-Identifier: GPL-3.0-or-later
rem Copyright (C) 2026 maxlinux2000
rem start-mcp-wikipedia.bat: arranca el servidor en primer plano (KASAII lo lanza y lo para).
rem kiwix-serve lo arranca el propio servidor como hijo suyo, asi muere con el.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  if /i "%KASAII_LANG%"=="es" (echo Falta .venv en %~dp0. Ejecuta install-windows.bat 1>&2
  ) else if /i "%KASAII_LANG%"=="fr" (echo .venv manquant dans %~dp0. Lancez install-windows.bat 1>&2
  ) else if /i "%KASAII_LANG%"=="it" (echo Manca .venv in %~dp0. Esegui install-windows.bat 1>&2
  ) else if /i "%KASAII_LANG%"=="de" (echo .venv fehlt in %~dp0. Starte install-windows.bat 1>&2
  ) else (echo .venv is missing in %~dp0. Run install-windows.bat 1>&2)
  exit /b 1
)
"%~dp0.venv\Scripts\python.exe" -X utf8 "%~dp0src\server.py" %*
