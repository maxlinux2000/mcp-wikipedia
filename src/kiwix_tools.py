# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
"""
kiwix_tools.py — descarga e instala kiwix-serve (paquete oficial kiwix-tools) en <carpeta>/bin.

Lo usan el instalador y la configuración inicial de la WebUI (si kiwix-serve falta).
Solo biblioteca estándar.

Seguridad: la suma publicada junto al paquete es OBLIGATORIA (.sha256 si existe; si no, el .md5 que
publica download.kiwix.org); si no se puede leer o no coincide, no se instala nada. KIWIX_TOOLS_VERSION fija una versión concreta
(p. ej. 3.7.0); sin ella se usa la más reciente del listado. KIWIX_TOOLS_MIRROR cambia la réplica.
"""
from __future__ import annotations

import hashlib
import os
import platform
import re
import sys
import tarfile
import tempfile
import threading
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import zim_download  # noqa: E402
from i18n import LocalizedError, t  # noqa: E402

DEFAULT_RELEASES = "https://download.kiwix.org/release/kiwix-tools/"
IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"


def releases_url() -> str:
    u = os.environ.get("KIWIX_TOOLS_MIRROR") or DEFAULT_RELEASES
    return u if u.endswith("/") else u + "/"


def exe_name() -> str:
    return "kiwix-serve.exe" if IS_WIN else "kiwix-serve"


def platform_keys() -> list:
    m = platform.machine().lower()
    if IS_WIN:
        return ["win-x86_64", "win-i686"] if m in ("amd64", "x86_64", "arm64") else ["win-i686"]
    if IS_MAC:
        return ["macos-arm64", "macos-x86_64"] if m in ("arm64", "aarch64") else ["macos-x86_64"]
    if m in ("x86_64", "amd64"):
        return ["linux-x86_64"]
    if m in ("aarch64", "arm64"):
        return ["linux-aarch64"]
    if m.startswith("armv7") or m.startswith("armv8l"):
        return ["linux-armv8", "linux-armhf", "linux-armv6"]
    if m in ("i386", "i486", "i586", "i686"):
        return ["linux-i586"]
    return []


def _version_key(v: str):
    return tuple(int(x) for x in re.findall(r"\d+", v))


def package_url() -> str:
    """URL del paquete para este sistema (versión fijada o la más reciente)."""
    keys = platform_keys()
    if not keys:
        raise LocalizedError("kiwix_no_binaries", system=f"{platform.system()} {platform.machine()}")
    base = releases_url()
    pinned = (os.environ.get("KIWIX_TOOLS_VERSION") or "").strip()
    try:
        with zim_download._open(base, timeout=30) as r:
            listing = r.read().decode("utf-8", "replace")
    except Exception as e:
        raise LocalizedError("read_failed", url=base, err=e)
    for key in keys:
        found = {}
        for m in re.finditer(rf"kiwix-tools_{re.escape(key)}-(\d[\w.\-]*?)\.(tar\.gz|zip)\b", listing):
            found[m.group(1)] = m.group(0)
        if pinned:
            match = [v for v in found if v == pinned or v.startswith(pinned + "-")]
            if match:
                return base + found[max(match, key=_version_key)]
        elif found:
            return base + found[max(found, key=_version_key)]
    raise LocalizedError("kiwix_no_package")


def install(bindir: Path, progress=None, cancel: threading.Event | None = None, log=print) -> Path:
    """Descarga, verifica (suma publicada obligatoria) y deja kiwix-serve en bindir. Lanza LocalizedError si falla."""
    url = package_url()
    log(t("kiwix_downloading", name=url.rsplit("/", 1)[-1]))
    bindir = Path(bindir)
    bindir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        arch = Path(td) / url.rsplit("/", 1)[-1]
        try:
            zim_download.download(url, arch, progress, cancel)
        except InterruptedError:
            raise
        except Exception as e:
            raise LocalizedError("download_failed", err=e)
        # Suma publicada junto al paquete: .sha256 si existe; si no, .md5 (es la que publica download.kiwix.org)
        expected = algo = None
        for ext, name in ((".sha256", "sha256"), (".md5", "md5")):
            try:
                with zim_download._open(url + ext, timeout=20) as r:
                    expected = r.read().decode("utf-8", "replace").split()[0].lower()
                    algo = name
                    break
            except Exception:
                continue
        if not expected:
            raise LocalizedError("sha_missing", url=url + ".sha256 / .md5")
        h = hashlib.new(algo)
        with open(arch, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        if h.hexdigest() != expected:
            raise LocalizedError("sha_mismatch")
        log(t("sha_ok"))
        wanted = re.compile(r"^(kiwix-serve(\.exe)?|.*\.dll)$", re.I)
        n = 0
        if arch.name.endswith(".zip"):
            with zipfile.ZipFile(arch) as z:
                for info in z.infolist():
                    name = Path(info.filename).name  # aplana: nada fuera de bindir
                    if not info.is_dir() and wanted.match(name):
                        (bindir / name).write_bytes(z.read(info))
                        n += 1
        else:
            with tarfile.open(arch) as tf:
                for mem in tf.getmembers():
                    name = Path(mem.name).name
                    if mem.isfile() and wanted.match(name):
                        (bindir / name).write_bytes(tf.extractfile(mem).read())
                        n += 1
        if not n:
            raise LocalizedError("kiwix_no_exe")
    exe = bindir / exe_name()
    if not exe.exists():
        raise LocalizedError("kiwix_no_exe")
    if not IS_WIN:
        exe.chmod(0o755)
    return exe
