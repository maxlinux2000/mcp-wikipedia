# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
"""
i18n.py — textos de mcp-wikipedia en español, inglés, francés e italiano (contrato KASAII, «Idioma»).

Los textos están en ficheros aparte, uno por idioma: src/i18n/{es,en,fr,it,de}.json (clave → texto).
El español es el texto de partida; los otros tres son traducciones completas. scripts/check_i18n.py
falla si a algún idioma le falta o le sobra una clave, o si no coinciden los huecos {…}.
Si falta una traducción concreta se usa el inglés y, si tampoco está, el español.

Idioma:
  * al arrancar o instalar: KASAII_LANG; si no está, el del sistema (si es uno de los cinco); si no, inglés;
  * en cada llamada MCP: cabeceras X-Kasaii-Lang o Accept-Language;
  * en la WebUI: ?lang= y postMessage({type: 'kasaii:lang'}).

Solo biblioteca estándar: lo usan el servidor y el instalador.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

SUPPORTED = ("es", "en", "fr", "it", "de")
I18N_DIR = Path(__file__).resolve().parent / "i18n"
_current = None
_cache: dict = {}


def messages(lang: str) -> dict:
    """Textos de un idioma (src/i18n/<lang>.json), cargados una vez."""
    if lang not in _cache:
        try:
            _cache[lang] = json.loads((I18N_DIR / f"{lang}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _cache[lang] = {}
    return _cache[lang]


def norm(value) -> str | None:
    """'es-ES', 'fr_CH.UTF-8', 'DE' → 'es' / 'fr' / 'de'; None si no es uno de los cinco."""
    v = str(value or "").strip().lower().replace("_", "-")
    v = v.split(":")[0].split(".")[0][:2]
    return v if v in SUPPORTED else None


def from_accept_language(header: str | None) -> str | None:
    if not header:
        return None
    items = []
    for i, part in enumerate(header.split(",")):
        bits = part.strip().split(";")
        q = 1.0
        for b in bits[1:]:
            if b.strip().startswith("q="):
                try:
                    q = float(b.strip()[2:])
                except ValueError:
                    q = 0
        items.append((-q, i, bits[0]))
    items = [it for it in sorted(items) if it[0] < 0 and it[2] and it[2] != "*"]
    if not items:
        return None
    # manda el idioma preferido; si no es uno de los cinco (sueco, portugués…), inglés
    return norm(items[0][2]) or "en"


def system_code() -> str | None:
    """Código de dos letras del idioma del sistema, sea cual sea ('de', 'sv', 'es'…), o None."""
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        v = os.environ.get(var)
        if v and v not in ("C", "POSIX", "C.UTF-8"):
            return _code(v)
    try:
        if os.name == "nt":
            import ctypes
            import locale
            lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return _code(locale.windows_locale.get(lcid, ""))
        if sys.platform == "darwin":
            out = subprocess.run(["defaults", "read", "-g", "AppleLocale"], capture_output=True,
                                 text=True, timeout=3).stdout
            return _code(out)
    except Exception:
        pass
    return None


def _code(value) -> str | None:
    v = str(value or "").strip().lower().replace("_", "-").split(":")[0].split(".")[0][:2]
    return v if len(v) == 2 and v.isalpha() else None


def system_lang() -> str | None:
    """Idioma del sistema si es uno de los cinco; si es otro (sueco, portugués…), inglés."""
    code = system_code()
    return (norm(code) or "en") if code else None


def default_lang() -> str:
    """KASAII_LANG → idioma del sistema → inglés. Un idioma que no es uno de los cinco cuenta como inglés."""
    env = os.environ.get("KASAII_LANG")
    if env and env.strip():
        return norm(env) or "en"
    return system_lang() or "en"


def wiki_default_lang() -> str:
    """Idioma propuesto para la Wikipedia (el contenido, no los mensajes). Si el sistema está en un idioma
    que KASAII no tiene (sueco, portugués…), KASAII habla inglés, pero la Wikipedia propuesta es la de ese idioma."""
    code = system_code()
    if code and code not in SUPPORTED:
        return code
    return current()


def set_lang(lang) -> str:
    global _current
    _current = norm(lang) or default_lang()
    return _current


def current() -> str:
    return _current or set_lang(None)


def t(key: str, lang: str | None = None, /, **kw) -> str:
    """t(clave, idioma, **datos). El idioma va siempre en posición: así un dato llamado `lang`
    (p. ej. «Wikipedia en '{lang}'») no se confunde con el idioma del mensaje."""
    lang = norm(lang) or current()
    text = messages(lang).get(key) or messages("en").get(key) or messages("es").get(key) or key
    if kw:
        try:
            return text.format(**kw)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def table(key: str) -> dict:
    """{es: …, en: …, fr: …, it: …, de: …} para mcp.json (display_name, description)."""
    return {lang: t(key, lang) for lang in SUPPORTED}


class LocalizedError(Exception):
    """Error con clave de texto: se traduce al idioma de quien lo va a leer."""

    def __init__(self, key: str, **params):
        self.key, self.params = key, params
        super().__init__(t(key, "en", **params))

    def render(self, lang: str | None = None) -> str:
        params = {k: (v.render(lang) if isinstance(v, LocalizedError) else v) for k, v in self.params.items()}
        return t(self.key, lang, **params)


def render(err, lang: str | None = None) -> str:
    return err.render(lang) if isinstance(err, LocalizedError) else str(err)
