#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
"""
zim_download.py — lista y descarga ZIM de Wikipedia (mini / nopic / maxi).

Solo biblioteca estándar: lo usan el instalador (con el Python del sistema) y la WebUI.
La descarga se reanuda: escribe en <fichero>.part y lo renombra al terminar.

    python src/zim_download.py --lang es              # pregunta qué versión
    python src/zim_download.py --lang es --flavour mini -y
"""
from __future__ import annotations

import os
import re
import shutil
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from i18n import LocalizedError, t  # noqa: E402

DEFAULT_MIRROR = "https://dumps.wikimedia.org/other/kiwix/zim/wikipedia/"
USER_AGENT = "mcp-wikipedia/2.0"
FLAVOURS = ("mini", "nopic", "maxi")


def flavour_description(flavour: str, lang: str | None = None) -> str:
    return t(f"flavour_{flavour}", lang)
SAFE_NAME = re.compile(r"^wikipedia_[a-z][a-z0-9\-]*_all_(mini|nopic|maxi)_\d{4}-\d{2}\.zim$")


_SSL = None


def ssl_context():
    """Contexto TLS con certificados también en macOS: el Python de python.org no trae ninguno
    hasta ejecutar «Install Certificates.command». Se usa entonces el almacén del sistema."""
    global _SSL
    if _SSL is None:
        import ssl
        ctx = ssl.create_default_context()
        if not ctx.cert_store_stats().get("x509_ca"):
            for cafile in ("/etc/ssl/cert.pem", "/private/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt"):
                if os.path.isfile(cafile):
                    try:
                        ctx.load_verify_locations(cafile)
                        break
                    except Exception:
                        pass
            try:
                import certifi  # si está instalado
                ctx.load_verify_locations(certifi.where())
            except Exception:
                pass
        _SSL = ctx
    return _SSL


def _open(url: str, method: str = "GET", headers: dict | None = None, timeout: float = 30):
    h = {"User-Agent": USER_AGENT, **(headers or {})}
    req = urllib.request.Request(url, headers=h, method=method)
    ctx = ssl_context() if url.lower().startswith("https:") else None
    return urllib.request.urlopen(req, timeout=timeout, context=ctx)


def remote_size(url: str) -> int:
    try:
        with _open(url, "HEAD", timeout=15) as r:
            return int(r.headers.get("Content-Length") or 0)
    except Exception:
        return 0


def list_available(lang: str, mirror: str = DEFAULT_MIRROR, with_sizes: bool = True) -> list:
    """Última versión de cada variante (mini/nopic/maxi) para un idioma."""
    lang = lang.strip().lower()
    if not re.fullmatch(r"[a-z][a-z0-9\-]{0,15}", lang):
        raise ValueError(f"Idioma no válido: {lang!r}")
    mirror = mirror if mirror.endswith("/") else mirror + "/"
    with _open(mirror, timeout=30) as r:
        listing = r.read().decode("utf-8", "replace")
    pat = re.compile(rf"wikipedia_{re.escape(lang)}_all_(mini|nopic|maxi)_(\d{{4}}-\d{{2}})\.zim")
    latest = {}
    for m in pat.finditer(listing):
        flavour, date = m.group(1), m.group(2)
        if flavour not in latest or date > latest[flavour][0]:
            latest[flavour] = (date, m.group(0))
    out = []
    for flavour in ("mini", "nopic", "maxi"):
        if flavour in latest:
            date, name = latest[flavour]
            url = mirror + name
            out.append({
                "file": name, "flavour": flavour, "date": date, "url": url,
                "description": flavour_description(flavour),
                "size": remote_size(url) if with_sizes else 0,
            })
    return out


def decimal(text: str, lang: str | None = None) -> str:
    """Coma decimal en es, fr, it y de; punto en en (contrato KASAII)."""
    import i18n
    return text.replace(".", ",") if (i18n.norm(lang) or i18n.current()) in ("es", "fr", "it", "de") else text


def human(n: float, lang: str | None = None) -> str:
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if n < 1024 or unit == "TiB":
            return f"{int(n)} B" if unit == "B" else decimal(f"{n:.1f} {unit}", lang)
        n /= 1024
    return str(n)


def download(url: str, dest: Path, progress=None, cancel: threading.Event | None = None,
             chunk: int = 1 << 20) -> Path:
    """Descarga con reanudación. progress(done, total) se llama a menudo. Lanza InterruptedError si se cancela."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    total = remote_size(url)
    have = part.stat().st_size if part.exists() else 0
    if total and have > total:
        part.unlink()
        have = 0
    if total:
        free = shutil.disk_usage(dest.parent).free
        if free < (total - have) * 1.05:
            raise LocalizedError("dl_no_space", dir=dest.parent, free=human(free), need=human(total - have))
    if total and have == total:
        os.replace(part, dest)
        return dest

    headers = {"Range": f"bytes={have}-"} if have else {}
    try:
        resp = _open(url, headers=headers, timeout=60)
    except urllib.error.HTTPError as e:
        if e.code == 416 and total and have >= total:
            os.replace(part, dest)
            return dest
        raise
    with resp:
        if have and resp.status != 206:  # el servidor no admite reanudar
            have = 0
        mode = "ab" if have else "wb"
        done = have
        last = 0.0
        with open(part, mode) as f:
            while True:
                if cancel is not None and cancel.is_set():
                    raise InterruptedError(t("dl_cancelled"))
                buf = resp.read(chunk)
                if not buf:
                    break
                f.write(buf)
                done += len(buf)
                now = time.monotonic()
                if progress and now - last > 0.3:
                    progress(done, total)
                    last = now
    if total and done < total:
        raise LocalizedError("dl_incomplete", done=human(done), total=human(total))
    if progress:
        progress(done, total or done)
    os.replace(part, dest)
    return dest


def _main() -> int:
    import argparse

    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description="Descarga Wikipedia en formato ZIM para Kiwix.")
    ap.add_argument("--lang", default=os.environ.get("WIKI_LANG", "en"))
    ap.add_argument("--flavour", choices=list(FLAVOURS))
    ap.add_argument("--dir", default=str(here.parent / "zim"))
    ap.add_argument("--mirror", default=os.environ.get("WIKI_ZIM_MIRROR", DEFAULT_MIRROR))
    ap.add_argument("-y", "--yes", action="store_true", help="sin preguntas (mini por defecto)")
    a = ap.parse_args()

    print(t("cli_looking", lang=a.lang, url=a.mirror))
    try:
        avail = list_available(a.lang, a.mirror)
    except Exception as e:
        print(t("cli_listing_failed", err=e), file=sys.stderr)
        return 1
    if not avail:
        print(t("cli_no_zim", lang=a.lang), file=sys.stderr)
        return 1
    by = {x["flavour"]: x for x in avail}
    for i, x in enumerate(avail, 1):
        print(f"  {i}) {x['flavour']:<6} {human(x['size']) if x['size'] else '?':>10}  {x['file']}  — {x['description']}")
    choice = a.flavour
    if not choice:
        if a.yes or not sys.stdin.isatty():
            choice = "mini" if "mini" in by else avail[0]["flavour"]
        else:
            while choice not in by:
                ans = input(t("cli_choose")).strip().lower()
                choice = avail[int(ans) - 1]["flavour"] if ans.isdigit() and 0 < int(ans) <= len(avail) else ans
    if choice not in by:
        print(t("cli_variant_missing", v=choice), file=sys.stderr)
        return 1
    item = by[choice]
    dest = Path(a.dir) / item["file"]
    if dest.exists():
        print(t("cli_exists", path=dest))
        return 0

    def bar(done, total):
        if total:
            pct = done * 100 / total
            sys.stdout.write(f"\r    {pct:5.1f}%  {human(done)} / {human(total)}   ")
        else:
            sys.stdout.write(f"\r    {human(done)}   ")
        sys.stdout.flush()

    print(t("cli_downloading", file=item["file"]))
    try:
        download(item["url"], dest, bar)
    except KeyboardInterrupt:
        print("\n" + t("cli_interrupted"))
        return 130
    except Exception as e:
        print(f"\n❌ {e.render() if isinstance(e, LocalizedError) else e}", file=sys.stderr)
        return 1
    print("\n" + t("cli_saved", path=dest))
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
