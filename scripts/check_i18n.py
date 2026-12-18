#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
"""
check_i18n.py — comprueba las traducciones de mcp-wikipedia (contrato KASAII, «Reglas de los cuatro idiomas»).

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
LANGS = ("es", "en", "fr", "it")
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
    if errors:
        print("\n".join("❌ " + e for e in errors))
        print(f"\n{len(errors)} error(es) en las traducciones.")
        return 1
    print(f"✅ Traducciones correctas: {len(ref)} claves en {', '.join(LANGS)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
