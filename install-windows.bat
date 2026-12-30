@echo off
rem SPDX-License-Identifier: GPL-3.0-or-later
rem Copyright (C) 2026 maxlinux2000
rem install-windows.bat - instala mcp-wikipedia para KASAII en Windows 10/11.
rem   install-windows.bat                  (pregunta que Wikipedia descargar)
rem   install-windows.bat --lang es -y     (Wikipedia en espanol, version mini, sin preguntas)
rem   install-windows.bat --help           (todas las opciones)
rem Mensajes: KASAII_LANG (es, en, fr, it, de), si no el idioma de Windows, si no ingles.
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
rem KASAII_PYTHON: el Python que da KASAII (en su instalador de Windows puede no haber Python en el sistema)
if defined KASAII_PYTHON if exist "%KASAII_PYTHON%" set PY="%KASAII_PYTHON%"
if not defined PY (where py >nul 2>nul && py -3 -c "import sys; sys.exit(0 if sys.version_info>=(3,9) else 1)" >nul 2>nul && set "PY=py -3")
if not defined PY (where python >nul 2>nul && python -c "import sys; sys.exit(0 if sys.version_info>=(3,9) else 1)" >nul 2>nul && set "PY=python")
if not defined PY goto :nopython
%PY% -X utf8 "%~dp0install.py" %*
set "RC=%ERRORLEVEL%"
rem Si se abrio con doble clic (y no desde KASAII), deja ver el resultado
if not defined KASAII echo %CMDCMDLINE% | find /i "/c" >nul && pause
exit /b %RC%

:nopython
set "L=%KASAII_LANG%"
if not defined L for /f "usebackq delims=" %%a in (`powershell -NoProfile -Command "(Get-UICulture).TwoLetterISOLanguageName" 2^>nul`) do set "L=%%a"
if /i "%L%"=="es" (echo Falta Python 3.9 o posterior. Instalalo con:
) else if /i "%L%"=="fr" (echo Python 3.9 ou ulterieur manque. Installez-le avec :
) else if /i "%L%"=="it" (echo Manca Python 3.9 o successivo. Installalo con:
) else if /i "%L%"=="de" (echo Python 3.9 oder neuer fehlt. Installiere es mit:
) else (echo Python 3.9 or later is missing. Install it with:)
echo    winget install -e --id Python.Python.3.12
echo    https://www.python.org/downloads/windows/  ("Add python.exe to PATH")
if not defined KASAII pause
exit /b 1
@echo off
rem SPDX-License-Identifier: GPL-3.0-or-later
rem Copyright (C) 2026 maxlinux2000
rem install-windows.bat - instala mcp-wikipedia para KASAII en Windows 10/11.
rem   install-windows.bat                  (pregunta que Wikipedia descargar)
rem   install-windows.bat --lang es -y     (Wikipedia en espanol, version mini, sin preguntas)
rem   install-windows.bat --help           (todas las opciones)
rem Mensajes: KASAII_LANG (es, en, fr, it, de), si no el idioma de Windows, si no ingles.
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PY="
rem KASAII_PYTHON: el Python que da KASAII (en su instalador de Windows puede no haber Python en el sistema)
if defined KASAII_PYTHON if exist "%KASAII_PYTHON%" set PY="%KASAII_PYTHON%"
if not defined PY (where py >nul 2>nul && py -3 -c "import sys; sys.exit(0 if sys.version_info>=(3,9) else 1)" >nul 2>nul && set "PY=py -3")
if not defined PY (where python >nul 2>nul && python -c "import sys; sys.exit(0 if sys.version_info>=(3,9) else 1)" >nul 2>nul && set "PY=python")
if not defined PY goto :nopython
%PY% -X utf8 "%~dp0install.py" %*
set "RC=%ERRORLEVEL%"
rem Si se abrio con doble clic (y no desde KASAII), deja ver el resultado
if not defined KASAII echo %CMDCMDLINE% | find /i "/c" >nul && pause
exit /b %RC%

:nopython
set "L=%KASAII_LANG%"
if not defined L for /f "usebackq delims=" %%a in (`powershell -NoProfile -Command "(Get-UICulture).TwoLetterISOLanguageName" 2^>nul`) do set "L=%%a"
if /i "%L%"=="es" (echo Falta Python 3.9 o posterior. Instalalo con:
) else if /i "%L%"=="fr" (echo Python 3.9 ou ulterieur manque. Installez-le avec :
) else if /i "%L%"=="it" (echo Manca Python 3.9 o successivo. Installalo con:
) else if /i "%L%"=="de" (echo Python 3.9 oder neuer fehlt. Installiere es mit:
) else (echo Python 3.9 or later is missing. Install it with:)
echo    winget install -e --id Python.Python.3.12
echo    https://www.python.org/downloads/windows/  ("Add python.exe to PATH")
if not defined KASAII pause
exit /b 1
