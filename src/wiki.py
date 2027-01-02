#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
"""
wiki.py — cliente de kiwix-serve: búsqueda y artículo en Markdown limpio.

Sustituye a buscar_wiki.sh (bash + curl) para que funcione igual en Linux, macOS y Windows.

Uso desde la línea de órdenes (con el servidor en marcha):
    python src/wiki.py "Marie Curie"
    python src/wiki.py --list "relatividad"
    python src/wiki.py --max-words 3000 "Segunda guerra mundial"
"""
from __future__ import annotations

import json
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

from bs4 import BeautifulSoup

try:
    from i18n import LocalizedError, t
except ImportError:  # al ejecutar wiki.py suelto desde otra carpeta
    import sys as _s
    from pathlib import Path as _P
    _s.path.insert(0, str(_P(__file__).resolve().parent))
    from i18n import LocalizedError, t

USER_AGENT = "mcp-wikipedia/2.0"

DROP_TAGS = ["script", "style", "link", "meta", "noscript", "nav", "footer", "header",
             "aside", "table", "sup", "img", "figure", "audio", "video", "button", "svg", "math"]
NOISY_CLASSES = ["kiwixNav", "kiwixfooter", "mw-jump-link", "infobox", "navbox", "thumb", "reference",
                 "mw-ref", "ext-phonos", "mw-editsection", "noprint", "hatnote", "metadata"]
STOP_SECTIONS = {
    "references", "notes", "footnotes", "external links", "see also", "further reading",
    "bibliography", "sources", "referencias", "notas", "enlaces externos", "véase también",
    "bibliografía", "fuentes", "leer más", "références", "liens externes", "voir aussi",
    "einzelnachweise", "weblinks", "literatur", "siehe auch", "note", "collegamenti esterni",
    "voci correlate", "referências", "ligações externas", "ver também",
}


class KiwixError(LocalizedError):
    pass


# kiwix-serve está en 127.0.0.1: nunca por el proxy del sistema (http_proxy sin no_proxy lo rompería)
_LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _fetch(url: str, timeout: float) -> tuple:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with _LOCAL.open(req, timeout=timeout) as r:
        charset = r.headers.get_content_charset() or "utf-8"
        return r.read().decode(charset, "replace"), r.geturl()


def _tidy(text: str) -> str:
    """Espacios: une el texto de los enlaces sin dejar «palabra , otra» ni «( texto )»."""
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([,.;:!?)\]»”])", r"\1", text)
    return re.sub(r"([(\[«“])\s+", r"\1", text)


def html_to_markdown(html: str, max_words: int) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    title = ""
    h1 = soup.find("h1")
    if h1:
        title = " ".join(h1.stripped_strings)
    elif soup.title:
        title = soup.title.get_text(strip=True)

    for el in soup(DROP_TAGS):
        el.decompose()
    for el in soup.find_all(class_=NOISY_CLASSES):
        el.decompose()
    content = soup.find("div", id="mw-content-text") or soup.find("body") or soup

    out, count, truncated = [], 0, False

    def add(text: str, prefix: str = "") -> None:
        nonlocal count, truncated
        if truncated:
            return
        words = text.split()
        if not words:
            return
        remaining = max_words - count
        if remaining <= 0:
            truncated = True
            return
        if len(words) > remaining:
            out.append(prefix + " ".join(words[:remaining]))
            count, truncated = max_words, True
            return
        out.append(prefix + text)
        count += len(words)

    if title and not content.find("h1"):
        add(title, "# ")
    for el in content.find_all(["h1", "h2", "h3", "h4", "h5", "h6", "p", "li"]):
        # un <li> o <p> dentro de otro ya se cuenta con su padre
        if el.name in ("p", "li") and el.find_parent("li"):
            continue
        text = _tidy(" ".join(el.stripped_strings))
        if not text:
            continue
        if el.name.startswith("h"):
            key = text.lower().strip(" .:")
            if key in STOP_SECTIONS or any(key.startswith(s) for s in STOP_SECTIONS):
                break
            add(text, "#" * int(el.name[1]) + " ")
        elif el.name == "li":
            add(text, "- ")
        else:
            add(text)

    md = "\n\n".join(out).strip()
    if truncated and md:
        md += "\n\n… [truncated]"
    return {"title": title, "markdown": md, "truncated": truncated, "words": count}


DISAMBIG_TITLE = re.compile(r"\((desambiguaci[oó]n|disambiguation|homonymie|begriffskl[aä]rung|desambigua[cç][aã]o|"
                            r"disambigua|desambiguació|argipena)\)\s*$", re.I)
DISAMBIG_TEXT = re.compile(r"(puede referirse a|may refer to|can refer to|peut (faire référence|désigner)|"
                           r"steht für|bezeichnet|può riferirsi|pode referir-se|pot referir-se|"
                           r"puede hacer referencia)", re.I)


def _fold(text: str) -> str:
    """minúsculas sin acentos ni signos, para comparar títulos"""
    t = unicodedata.normalize("NFKD", text or "")
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[\W_]+", " ", t).strip().lower()


def is_disambiguation(title: str, markdown: str) -> bool:
    if DISAMBIG_TITLE.search(title or ""):
        return True
    head = (markdown or "")[:600]
    return bool(DISAMBIG_TEXT.search(head))


class Kiwix:
    """Cliente mínimo de kiwix-serve 3.x (búsqueda por /search y artículos por /content)."""

    def __init__(self, base_url: str, book: str | None = None, timeout: float = 15.0):
        self.base = base_url.rstrip("/")
        self.book = book
        self.timeout = timeout
        self._netloc = urllib.parse.urlparse(self.base).netloc
        self._prefix = f"/content/{book}" if book else ""

    # -- búsqueda
    def search(self, query: str, limit: int = 10) -> list:
        limit = max(1, min(int(limit), 50))
        attempts = [{}]
        if self.book:
            attempts += [{"books.name": self.book}, {"content": self.book}]
        last = None
        for extra in attempts:
            params = {"pattern": query, "pageLength": str(limit), **extra}
            url = f"{self.base}/search?{urllib.parse.urlencode(params)}"
            try:
                html, _ = _fetch(url, self.timeout)
                return self._parse_results(html)[:limit]
            except urllib.error.HTTPError as e:
                last = e
                if e.code not in (400, 404, 500):
                    break
            except Exception as e:  # sin conexión, tiempo agotado…
                raise KiwixError("kx_unreachable", url=self.base, err=e) from e
        raise KiwixError("kx_search_failed", err=last)

    def _parse_results(self, html: str) -> list:
        soup = BeautifulSoup(html, "html.parser")
        box = soup.find("div", class_="results") or soup
        results = []
        items = box.find_all("li") or [box]
        for li in items:
            a = li.find("a", href=True)
            if not a:
                continue
            path = self._path(a["href"])
            if not path:
                continue
            m = re.match(r"^(/content/[^/]+)/", path)
            if m and not self._prefix:
                self._prefix = m.group(1)
            cite = li.find("cite")
            info = li.find(class_="informations")
            title = " ".join(a.stripped_strings) or urllib.parse.unquote(path.rsplit("/", 1)[-1]).replace("_", " ")
            snippet = _tidy(cite.get_text(" ", strip=True)) if cite else ""
            if title and snippet.startswith(title + " "):
                snippet = snippet[len(title) + 1:]  # kiwix repite el título al principio
            results.append({
                "title": title,
                "path": path,
                "url": self.base + path,
                "snippet": snippet,
                "info": info.get_text(" ", strip=True) if info else "",
                "disambiguation": bool(DISAMBIG_TITLE.search(title)),
            })
        return results

    def _path(self, href: str) -> str:
        """Ruta (codificada) dentro de kiwix-serve. Rechaza enlaces a otros servidores."""
        full = urllib.parse.urljoin(self.base + "/", href)
        u = urllib.parse.urlparse(full)
        if u.scheme not in ("http", "https") or u.netloc != self._netloc:
            return ""
        path = urllib.parse.quote(urllib.parse.unquote(u.path), safe="/()!$&'*+,;=:@-._~")
        return path + (("?" + u.query) if u.query else "")

    def normalize(self, ref: str) -> str:
        """Acepta una URL, una ruta (codificada o no), «Julio_César» o «Julio César»."""
        ref = (ref or "").strip()
        if ref.startswith(("http://", "https://")) or ref.startswith("/content/"):
            return self._path(ref)
        if ref.startswith("/"):
            ref = ref.lstrip("/")
        if self._prefix:
            return self._path(f"{self._prefix}/{ref.replace(' ', '_')}")
        return self._path("/" + ref)

    # -- artículos
    def article(self, path_or_url: str, max_words: int) -> dict:
        path = self.normalize(path_or_url)
        if not path or not path.startswith("/"):
            raise KiwixError("kx_bad_path", path=path_or_url)
        try:
            html, final = _fetch(self.base + path, self.timeout)
        except urllib.error.HTTPError as e:
            raise KiwixError("kx_http", code=e.code, path=path) from e
        except Exception as e:
            raise KiwixError("kx_unreachable", url=self.base, err=e) from e
        art = html_to_markdown(html, max_words)
        art["path"] = self._path(final) or path
        art["url"] = self.base + art["path"]
        art["disambiguation"] = is_disambiguation(art["title"], art["markdown"])
        art["options"] = self._options(html, final) if art["disambiguation"] else []
        return art

    def _options(self, html: str, page_url: str) -> list:
        """En una desambiguación: el primer enlace de cada elemento de lista, con su ruta."""
        soup = BeautifulSoup(html, "html.parser")
        content = soup.find("div", id="mw-content-text") or soup.find("body") or soup
        seen, out = set(), []
        for li in content.find_all("li"):
            a = li.find("a", href=True)
            if not a:
                continue
            path = self._path(urllib.parse.urljoin(page_url, a["href"]))  # relativo a la página
            if not path.startswith("/content/") or path in seen:
                continue
            seen.add(path)
            title = " ".join(a.stripped_strings)
            text = re.sub(r"\s+", " ", li.get_text(" ", strip=True))
            if text.startswith(title):
                text = text[len(title):].lstrip(" ,:;–—-")
            out.append({"title": title, "text": text[:160], "path": path})
            if len(out) >= 40:
                break
        return out

    def by_title(self, title: str, max_words: int):
        """Abre directamente el artículo con ese título exacto (o su redirección). None si no existe.
        Los títulos de Wikipedia solo ignoran la mayúscula inicial, así que también prueba
        «Julio césar» y «Julio César» para «julio césar»."""
        if not self._prefix:
            return None
        t = " ".join(title.split())
        cands = []
        for c in (t, t[:1].upper() + t[1:], t[:1].upper() + t[1:].lower(),
                  " ".join(w[:1].upper() + w[1:] for w in t.split(" "))):
            if c and c not in cands:
                cands.append(c)
        for c in cands:
            try:
                return self.article(f"{self._prefix}/{c.replace(' ', '_')}", max_words)
            except KiwixError:
                continue
        return None

    def title_path(self, query: str):
        """Ruta del artículo cuyo título coincide con la consulta sin contar mayúsculas ni tildes
        («julio cesar» → /content/…/Julio_César), con el índice de títulos de kiwix (/suggest). None si no hay."""
        if not self._prefix:
            return None
        book = self._prefix.rsplit("/", 1)[-1]
        url = f"{self.base}/suggest?{urllib.parse.urlencode({'content': book, 'term': query, 'count': '40'})}"
        try:
            text, _ = _fetch(url, self.timeout)
            items = json.loads(text)
        except Exception:  # kiwix-serve antiguo o sin índice de títulos
            return None
        q = _fold(query)
        for it in items if isinstance(items, list) else []:
            if not isinstance(it, dict) or it.get("kind") != "path" or not it.get("path"):
                continue
            if _fold(it.get("value", "")) == q:
                self._last_title = it.get("value") or ""
                return f"{self._prefix}/{it['path']}"
        return None

    def search_titled(self, query: str, limit: int = 10) -> list:
        """Como search(), pero si un artículo se titula igual que la consulta (sin contar mayúsculas ni tildes)
        va el primero, aunque la búsqueda de texto lo deje fuera («julio cesar» → «Julio César»)."""
        results = self.search(query, limit)
        path = self.title_path(query)
        if path:
            same = [r for r in results if r["path"] == path]
            rest = [r for r in results if r["path"] != path]
            top = same[0] if same else {"title": getattr(self, "_last_title", "") or query, "path": path,
                                        "url": self.base + path, "snippet": "", "disambiguation": False}
            results = ([top] + rest)[:max(1, int(limit))]
        return results

    def first(self, query: str, max_words: int):
        """Mejor artículo para la consulta: título exacto primero; si no, la búsqueda,
        evitando páginas de desambiguación. Si solo hay desambiguación, la devuelve con sus opciones."""
        if not self._prefix:
            try:
                self.search(query, limit=1)  # descubre el prefijo /content/<libro>
            except KiwixError:
                pass
        fallback = None
        art = self.by_title(query, max_words)
        if not (art and art["markdown"] and not art["disambiguation"]):
            path = self.title_path(query)  # mismo título con otras mayúsculas o sin tildes
            if path:
                try:
                    found = self.article(path, max_words)
                    if found["markdown"] and (not found["disambiguation"] or not art):
                        art = found
                except KiwixError:
                    pass
        if art and art["markdown"]:
            if not art["disambiguation"]:
                return art
            fallback = art
        results = self.search(query, limit=10)
        if not results and fallback:
            return fallback
        q = _fold(query)
        ranked = sorted(results, key=lambda r: (r["disambiguation"], _fold(r["title"]) != q))
        tries = 0
        for r in ranked:
            if fallback and r["path"] == fallback["path"]:
                continue
            if r["disambiguation"] and fallback:
                continue
            cand = self.article(r["path"], max_words)
            if not cand["title"]:
                cand["title"] = r["title"]
            if not cand["disambiguation"] and cand["markdown"]:
                return cand
            fallback = fallback or cand
            tries += 1
            if tries >= 3:
                break
        return fallback


def _main() -> int:
    import argparse
    import json
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import runtime as rt

    ap = argparse.ArgumentParser(description="Busca en la Wikipedia local (servidor en marcha).")
    ap.add_argument("query", nargs="+")
    ap.add_argument("--max-words", type=int, default=None)
    ap.add_argument("--list", action="store_true", help="solo lista resultados")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    settings = rt.Settings.load()
    kport = rt.read_mcp_json().get("kiwix_port") or settings.pinned_kiwix_port or rt.DEFAULT_KIWIX_PORT
    k = Kiwix(f"http://127.0.0.1:{kport}")
    query = " ".join(a.query)
    try:
        if a.list:
            res = k.search(query, 10)
            if a.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                for i, r in enumerate(res, 1):
                    print(f"{i}. {r['title']} — {r['snippet'][:120]}")
            return 0
        art = k.first(query, a.max_words or settings.default_max_words)
    except KiwixError as e:
        print(f"❌ {e.render()} {t('cli_not_running')}", file=sys.stderr)
        return 1
    if not art:
        print(t("cli_no_results", q=query))
        return 0
    print(json.dumps(art, ensure_ascii=False, indent=2) if a.json else art["markdown"])
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
