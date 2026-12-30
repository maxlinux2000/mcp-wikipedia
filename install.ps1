# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
#
# install.ps1 - instala mcp-wikipedia para KASAII en Windows (orden de la tienda de KASAII).
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Target <carpeta> -NoService
#   powershell -ExecutionPolicy Bypass -File install.ps1            (instalacion a mano, con preguntas)
# -Target y no -Home: $Home es una variable reservada de PowerShell.
# Mensajes: KASAII_LANG (es, en, fr, it, de), si no el idioma de Windows, si no ingles.
param(
    [string]$Target = "",
    [switch]$NoService,
    [switch]$Service,
    [switch]$Yes,
    [string]$Lang = "",
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$Rest = @()
)
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

function Get-UiLang {
    $l = $env:KASAII_LANG
    if (-not $l) { try { $l = (Get-UICulture).TwoLetterISOLanguageName } catch { $l = "en" } }
    $l = "$l".ToLower()
    if ($l.Length -gt 2) { $l = $l.Substring(0, 2) }
    if (@("es", "en", "fr", "it", "de") -contains $l) { return $l }
    return "en"
}

function Test-Python([string]$exe, [string[]]$pre) {
    try {
        & $exe @pre -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" *> $null
        return ($LASTEXITCODE -eq 0)
    } catch { return $false }
}

# Python: el de KASAII (KASAII_PYTHON), si no el lanzador py, si no python
$py = $null
$pre = @()
if ($env:KASAII_PYTHON -and (Test-Path -LiteralPath $env:KASAII_PYTHON)) {
    $py = $env:KASAII_PYTHON
} elseif ((Get-Command py -ErrorAction SilentlyContinue) -and (Test-Python "py" @("-3"))) {
    $py = "py"; $pre = @("-3")
} elseif ((Get-Command python -ErrorAction SilentlyContinue) -and (Test-Python "python" @())) {
    $py = "python"
}
if (-not $py) {
    $msg = @{
        es = "Falta Python 3.9 o posterior. Instálalo con: winget install -e --id Python.Python.3.12";
        en = "Python 3.9 or later is missing. Install it with: winget install -e --id Python.Python.3.12";
        fr = "Python 3.9 ou ultérieur manque. Installez-le avec : winget install -e --id Python.Python.3.12";
        it = "Manca Python 3.9 o successivo. Installalo con: winget install -e --id Python.Python.3.12";
        de = "Python 3.9 oder neuer fehlt. Installiere es mit: winget install -e --id Python.Python.3.12"
    }
    Write-Host ("❌ " + $msg[(Get-UiLang)])
    exit 1
}

$argsList = @("-X", "utf8", (Join-Path $here "install.py"))
if ($Target) { $argsList += @("--home", $Target) }
if ($NoService) { $argsList += "--no-service" }
if ($Service) { $argsList += "--service" }
if ($Yes -or $env:KASAII -eq "1") { $argsList += "-y" }  # desde KASAII: sin preguntas
if ($Lang) { $argsList += @("--lang", $Lang) }
if ($Rest) { $argsList += $Rest }

& $py @pre @argsList
exit $LASTEXITCODE
