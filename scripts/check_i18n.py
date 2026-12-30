#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
"""
check_i18n.py — comprueba las traducciones de mcp-wikipedia (contrato KASAII, «Reglas de los cinco idiomas»).

Falla (código 1) si:
  * a algún idioma le falta o le sobra una clave respecto al español, o tiene textos vacíos;
  * los huecos {…} de un texto no coinciden entre idiomas;
  * el código usa una clave que no está en los ficheros;
  * un nombre propio aparece traducido (Wikipedia, KASAII…).
Uso: python scripts/check_i18n.py
"""
from __future__ import annotations

import json
import re
import string
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
I18N = ROOT / "src" / "i18n"
LANGS = ("es", "en", "fr", "it", "de")
FORBIDDEN = {"Wikipédia": "Wikipedia", "Wikipedià": "Wikipedia", "Kasaii": "KASAII"}


def fields(text: str) -> set:
    try:
        return {f for _, f, _, _ in string.Formatter().parse(text) if f}
    except ValueError:
        return {"<formato roto>"}


def used_keys() -> set:
    keys = set()
    for f in [*(ROOT / "src").glob("*.py"), ROOT / "install.py", ROOT / "installer_ui.py"]:
        src = f.read_text(encoding="utf-8")
        for pat in (r'\bt\(\s*"([a-z_0-9]+)"', r"\bt\(\s*'([a-z_0-9]+)'", r'\btr\(\s*"([a-z_0-9]+)"',
                    r'(?:LocalizedError|KiwixError)\(\s*"([a-z_0-9]+)"'):
            keys |= set(re.findall(pat, src))
    keys |= {f"flavour_{x}" for x in ("mini", "nopic", "maxi")}
    keys |= {f"step_{x}" for x in ("services", "copy", "config", "venv", "kiwix", "zim", "service")}
    keys |= {"mcp_description", "mcp_display_name"}
    for html, prefix in ((ROOT / "src" / "webui" / "index.html", "web."), (ROOT / "installer_ui.html", "inst.")):
        src = html.read_text(encoding="utf-8")
        found = set(re.findall(r'\bt\(\s*"([a-z_0-9]+)"', src))
        found |= set(re.findall(r'data-i18n(?:-html|-ph|-title)?="([a-z_0-9]+)"', src))
        for a, b in re.findall(r'\bt\([^()"]*\?\s*"([a-z_0-9]+)"\s*:\s*"([a-z_0-9]+)"', src):  # t(x ? "a" : "b")
            found |= {a, b}
        keys |= {prefix + k for k in found}
    return keys


ROOT = I18N.parent.parent
READMES = {"es": "README.md", "en": "README.en.md", "fr": "README.fr.md", "it": "README.it.md", "de": "README.de.md"}
FLAGS = ("🇪🇸 [Español](README.md) · 🇬🇧 [English](README.en.md) · 🇫🇷 [Français](README.fr.md) · "
         "🇮🇹 [Italiano](README.it.md) · 🇩🇪 [Deutsch](README.de.md)")


def check_store_card() -> list:
    """kasaii.json: cada tabla por idioma tiene los cinco idiomas; summary, máx. 80 caracteres."""
    errors = []
    try:
        card = json.loads((ROOT / "kasaii.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return [f"kasaii.json: no se puede leer ({e})"]

    def walk(node, where):
        if isinstance(node, dict):
            if "es" in node and "en" in node:  # tabla por idioma
                for lang in LANGS:
                    if not node.get(lang):
                        errors.append(f"kasaii.json: falta «{lang}» en {where}")
                for lang, text in node.items():
                    if lang not in LANGS:
                        errors.append(f"kasaii.json: idioma desconocido «{lang}» en {where}")
                    if where == "summary" and isinstance(text, str) and len(text) > 80:
                        errors.append(f"kasaii.json: summary.{lang} tiene {len(text)} caracteres (máx. 80)")
                return
            for k, v in node.items():
                walk(v, f"{where}.{k}" if where else k)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{where}[{i}]")

    walk(card, "")
    return errors


def check_readmes() -> list:
    """Los cinco README existen y empiezan por la misma barra de banderas."""
    errors = []
    for lang, name in READMES.items():
        try:
            first = (ROOT / name).read_text(encoding="utf-8").splitlines()[0].strip()
        except (OSError, IndexError):
            errors.append(f"falta {name}")
            continue
        if first != FLAGS:
            errors.append(f"{name}: la primera línea no es la barra de banderas de los cinco idiomas")
    return errors


def check_hardcoded_lists() -> list:
    """Listas de idiomas escritas a mano en el código a las que les falta alguno de los cinco."""
    import re
    pat = re.compile(r"\bes\W{1,6}en\W{1,6}fr\W{1,6}it\b")
    errors = []
    for f in sorted(ROOT.rglob("*")):
        if f.suffix not in (".py", ".html", ".js", ".sh", ".ps1", ".bat") or ".venv" in f.parts or f.name == "check_i18n.py":
            continue
        for n, line in enumerate(f.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
            for m in pat.finditer(line):
                rest = line[m.end():m.end() + 12]
                if not re.match(r"\W{1,6}de\b", rest):
                    errors.append(f"{f.relative_to(ROOT)}:{n}: lista de idiomas sin «de»: {line.strip()[:90]}")
    return errors


def main() -> int:
    errors = []
    data = {}
    for lang in LANGS:
        try:
            data[lang] = json.loads((I18N / f"{lang}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            errors.append(f"{lang}.json: no se puede leer ({e})")
            data[lang] = {}
    ref = set(data["es"])
    for lang in LANGS:
        keys = set(data[lang])
        for k in sorted(ref - keys):
            errors.append(f"{lang}: falta la clave {k}")
        for k in sorted(keys - ref):
            errors.append(f"{lang}: sobra la clave {k}")
        for k, v in data[lang].items():
            if not isinstance(v, str) or not v.strip():
                errors.append(f"{lang}: texto vacío en {k}")
            elif k in data["es"] and fields(v) != fields(data["es"][k]):
                errors.append(f"{lang}: huecos distintos en {k}: {sorted(fields(v))} ≠ {sorted(fields(data['es'][k]))}")
            for bad, good in FORBIDDEN.items():
                if isinstance(v, str) and bad in v:
                    errors.append(f"{lang}: nombre propio traducido en {k}: «{bad}» (debe ser «{good}»)")
    for k in sorted(used_keys() - ref):
        errors.append(f"el código usa la clave {k}, que no está en los ficheros")
    errors += check_store_card() + check_readmes() + check_hardcoded_lists()
    if errors:
        print("\n".join("❌ " + e for e in errors))
        print(f"\n{len(errors)} error(es) en las traducciones.")
        return 1
    print(f"✅ Traducciones correctas: {len(ref)} claves en {', '.join(LANGS)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
