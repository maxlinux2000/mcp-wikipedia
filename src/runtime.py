# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
"""
runtime.py — piezas de arranque de mcp-wikipedia (contrato KASAII).

- Configuración: <carpeta>/mcp-wikipedia.env (CLAVE=valor), con el entorno por encima.
- Puertos: uno libre por encima de 10000, mejor el de la vez anterior.
- mcp.json: escritura atómica, conservando `enabled` y las claves desconocidas.
- Bloqueo de instancia única (se libera solo si el proceso muere, también con taskkill /F).
- kiwix-serve como proceso HIJO (mismo grupo de procesos, sin ventana en Windows).

Solo usa la biblioteca estándar (más psutil, opcional, para limpiar restos).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import i18n
from i18n import LocalizedError, t

VERSION = "2.0.0"
SERVER_NAME = "wikipedia"
TOKEN_ENV = "MCP_WIKIPEDIA_TOKEN"
ENV_FILE_NAME = "mcp-wikipedia.env"
IS_WINDOWS = os.name == "nt"
IS_MAC = sys.platform == "darwin"

PORT_MIN, PORT_MAX = 10000, 11999
DEFAULT_MCP_PORT = 10003
DEFAULT_KIWIX_PORT = 10002
# Puertos que los navegadores bloquean (ERR_UNSAFE_PORT): la WebUI no se vería
BROWSER_BLOCKED_PORTS = {10080}

# Carpeta del servidor: ~/IA/MCP/wikipedia (src/ está dentro)
ROOT = Path(__file__).resolve().parent.parent
MCP_JSON = ROOT / "mcp.json"
ENV_FILE = ROOT / ENV_FILE_NAME
LOCK_FILE = ROOT / ".mcp-wikipedia.lock"
KIWIX_PID_FILE = ROOT / ".kiwix.pid"

DEFAULTS = {
    "WIKI_LANG": "",  # vacío: i18n.wiki_default_lang() (idioma de KASAII o, si no es uno de los cuatro, el del sistema)
    "WIKI_ZIM": "",            # nombre del .zim en WIKI_ZIM_DIR (o ruta absoluta); vacío = el más reciente del idioma
    "WIKI_ZIM_DIR": "",        # vacío = <carpeta>/zim
    "KIWIX_SERVE": "",         # vacío = <carpeta>/bin/kiwix-serve, luego el PATH
    "DEFAULT_MAX_WORDS": "1000",
    "MAX_WORDS_LIMIT": "8000",
    "MCP_TIMEOUT": "30",
    "MCP_CORS_ORIGINS": "",    # vacío = solo páginas de este equipo; "*" = cualquiera (no recomendado)
    "MCP_PORT": "",            # fija el puerto MCP/WebUI (vacío = automático)
    "KIWIX_PORT": "",          # fija el puerto de kiwix-serve (vacío = automático)
    "WIKI_ZIM_MIRROR": "https://dumps.wikimedia.org/other/kiwix/zim/wikipedia/",
    "KIWIX_TOOLS_VERSION": "",  # kiwix-tools fijo (p. ej. 3.7.0); vacío = el más reciente
    "KIWIX_TOOLS_MIRROR": "",
    TOKEN_ENV: "",
}

# Claves que versiones antiguas guardaban en mcp.json
LEGACY_JSON_KEYS = {
    "wiki_lang": "WIKI_LANG",
    "default_max_words": "DEFAULT_MAX_WORDS",
    "max_words_limit": "MAX_WORDS_LIMIT",
}


# Las direcciones locales (kiwix-serve, otra instancia) nunca van por el proxy del sistema
LOCAL_HTTP = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def log(msg: str) -> None:
    print(msg, flush=True)


# --------------------------------------------------------------------------- .env
_ENV_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$")


def read_env_file(path: Path) -> dict:
    data = {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return data
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = _ENV_LINE.match(line)
        if not m:
            continue
        key, val = m.group(1), m.group(2)
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
            val = val[1:-1]
        data[key] = val
    return data


def atomic_write_text(path: Path, text: str) -> None:
    """Escribe a un temporal en la misma carpeta y hace os.replace (con reintentos en Windows)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="." + path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        for attempt in range(20):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:  # Windows: otro proceso tiene el fichero abierto
                if attempt == 19:
                    raise
                time.sleep(0.05)
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass


def update_env_file(path: Path, updates: dict) -> None:
    """Cambia o añade claves conservando comentarios y el resto de líneas."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    pending = dict(updates)
    out = []
    for line in lines:
        m = _ENV_LINE.match(line) if not line.lstrip().startswith("#") else None
        if m and m.group(1) in pending:
            out.append(f"{m.group(1)}={pending.pop(m.group(1))}")
        else:
            out.append(line)
    for k, v in pending.items():
        out.append(f"{k}={v}")
    atomic_write_text(path, "\n".join(out).rstrip("\n") + "\n")


# --------------------------------------------------------------------------- mcp.json
def read_mcp_json() -> dict:
    try:
        data = json.loads(MCP_JSON.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_mcp_json(port: int, kiwix_port: int | None, token: str, setup: bool = False) -> dict:
    """Reescribe mcp.json con la url real. Conserva `enabled` y las claves desconocidas."""
    data = read_mcp_json()
    data["name"] = SERVER_NAME
    # display_name y description por idioma (contrato KASAII, «Idioma»); se respetan si el usuario los cambió
    # (las tablas por idioma son nuestras y se refrescan; un texto propio del usuario se respeta)
    if isinstance(data.get("display_name"), dict) or data.get("display_name") in (None, "", "Wikipedia"):
        data["display_name"] = i18n.table("mcp_display_name")
    # 🌐 en todas partes (KASAII, WebUI, instalador). 📚 es del RAG: si quedó de una versión anterior, se corrige.
    if data.get("icon") in (None, "", "📚", "🧩"):
        data["icon"] = "🌐"
    desc = data.get("description")
    if not desc or isinstance(desc, dict) or (isinstance(desc, str) and desc.startswith("Wikipedia local (Kiwix)")):
        data["description"] = i18n.table("mcp_description")
    data.setdefault("enabled", True)
    data["icon_url"] = f"http://127.0.0.1:{port}/icon.svg"
    data["transport"] = "streamable-http"
    data["url"] = f"http://127.0.0.1:{port}/mcp"
    data["web_url"] = f"http://127.0.0.1:{port}/"
    # Configuración inicial (contrato KASAII): mientras no haya ninguna Wikipedia descargada
    if setup:
        data["setup_url"] = f"http://127.0.0.1:{port}/setup"
    else:
        data.pop("setup_url", None)
    data["port"] = port
    data["path"] = "/mcp"
    if kiwix_port:
        data["kiwix_port"] = kiwix_port
    if token:
        data["auth"] = {"type": "bearer", "token_env": TOKEN_ENV}
    else:
        data.pop("auth", None)
    data["version"] = VERSION
    atomic_write_text(MCP_JSON, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    return data


# --------------------------------------------------------------------------- configuración
def _int(value, default: int, lo: int, hi: int) -> int:
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))


def _port_or_none(value):
    try:
        p = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    return p if 1024 <= p <= 65535 else None


class Settings:
    def __init__(self, values: dict):
        self.values = values

    @classmethod
    def load(cls) -> "Settings":
        values = dict(DEFAULTS)
        file_vals = read_env_file(ENV_FILE)
        # Compatibilidad: claves que antes vivían en mcp.json, si el .env no las tiene
        legacy = read_mcp_json()
        for jkey, ekey in LEGACY_JSON_KEYS.items():
            if ekey not in file_vals and legacy.get(jkey) not in (None, ""):
                values[ekey] = str(legacy[jkey])
        values.update({k: v for k, v in file_vals.items()})
        for k in DEFAULTS:
            if os.environ.get(k):
                values[k] = os.environ[k]
        return cls(values)

    def get(self, key: str, default: str = "") -> str:
        return str(self.values.get(key, default) or "")

    @property
    def lang(self) -> str:
        return (self.get("WIKI_LANG") or i18n.wiki_default_lang()).strip().lower()

    @property
    def zim_dir(self) -> Path:
        d = self.get("WIKI_ZIM_DIR").strip()
        p = Path(os.path.expanduser(d)) if d else ROOT / "zim"
        return p if p.is_absolute() else ROOT / p

    @property
    def max_words_limit(self) -> int:
        return _int(self.get("MAX_WORDS_LIMIT"), 8000, 100, 100000)

    @property
    def default_max_words(self) -> int:
        return _int(self.get("DEFAULT_MAX_WORDS"), 1000, 50, self.max_words_limit)

    @property
    def timeout(self) -> float:
        try:
            return max(5.0, float(self.get("MCP_TIMEOUT") or 30))
        except ValueError:
            return 30.0

    @property
    def token(self) -> str:
        return self.get(TOKEN_ENV).strip()

    @property
    def cors_origins(self) -> list:
        """Orígenes web extra permitidos en /mcp, además de los de este equipo (127.0.0.1/localhost)."""
        return [o.strip().rstrip("/") for o in self.get("MCP_CORS_ORIGINS").split(",") if o.strip()]

    @property
    def pinned_mcp_port(self):
        return _port_or_none(self.get("MCP_PORT"))

    @property
    def pinned_kiwix_port(self):
        return _port_or_none(self.get("KIWIX_PORT"))

    @property
    def mirror(self) -> str:
        m = self.get("WIKI_ZIM_MIRROR") or DEFAULTS["WIKI_ZIM_MIRROR"]
        return m if m.endswith("/") else m + "/"


# --------------------------------------------------------------------------- ZIM
ZIM_NAME = re.compile(
    r"^wikipedia_(?P<lang>[a-z][a-z0-9\-]*)_(?P<scope>[a-z0-9\-]+?)_(?P<flavour>mini|nopic|maxi)_(?P<date>\d{4}-\d{2})\.zim$"
)


def zim_info(path: Path) -> dict:
    m = ZIM_NAME.match(path.name)
    try:
        size = path.stat().st_size
    except OSError:
        size = 0
    info = {"file": path.name, "path": str(path), "size": size}
    if m:
        info.update(m.groupdict())
    return info


def list_zims(zim_dir: Path) -> list:
    try:
        return sorted((p for p in zim_dir.glob("*.zim") if p.is_file()), key=lambda p: p.name)
    except OSError:
        return []


def pick_zim(settings: Settings):
    """ZIM a servir: WIKI_ZIM si existe; si no, el más reciente del idioma; si no, el más reciente de todos."""
    zim_dir = settings.zim_dir
    explicit = settings.get("WIKI_ZIM").strip()
    if explicit:
        p = Path(os.path.expanduser(explicit))
        if not p.is_absolute():
            p = zim_dir / p
        if p.is_file():
            return p
        log(t("log_zim_missing", zim=explicit))
    zims = list_zims(zim_dir)

    def key(p: Path):
        i = zim_info(p)
        return (i.get("date", ""), {"maxi": 3, "nopic": 2, "mini": 1}.get(i.get("flavour", ""), 0))

    same_lang = [p for p in zims if zim_info(p).get("lang") == settings.lang]
    if same_lang:
        return max(same_lang, key=key)
    if zims:
        chosen = max(zims, key=key)
        log(t("log_zim_other_lang", lang=settings.lang, file=chosen.name))
        return chosen
    return None


# --------------------------------------------------------------------------- kiwix-serve
def kiwix_exe_name() -> str:
    return "kiwix-serve.exe" if IS_WINDOWS else "kiwix-serve"


def find_kiwix(settings: Settings):
    explicit = settings.get("KIWIX_SERVE").strip()
    if explicit:
        p = Path(os.path.expanduser(explicit))
        if not p.is_absolute():
            p = ROOT / p
        if p.is_file():
            return str(p)
        log(t("log_kiwix_path_missing", path=explicit))
    local = ROOT / "bin" / kiwix_exe_name()
    if local.is_file():
        return str(local)
    found = shutil.which("kiwix-serve")
    if found:
        return found
    # Un programa abierto desde el Dock/escritorio no hereda el PATH de la terminal
    extra = ["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/snap/bin"] if not IS_WINDOWS else []
    for d in extra:
        p = Path(d) / "kiwix-serve"
        if p.is_file():
            return str(p)
    return None


# --------------------------------------------------------------------------- puertos
def _socket_opts(sock: socket.socket) -> None:
    if IS_WINDOWS:
        opt = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
        if opt is not None:
            sock.setsockopt(socket.SOL_SOCKET, opt, 1)
    else:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)


def port_answers(port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def port_is_free(port: int) -> bool:
    if port_answers(port, 0.2):
        return False
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        _socket_opts(s)
        s.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def candidate_ports(preferred, exclude=()):
    seen = set(exclude) | BROWSER_BLOCKED_PORTS
    p = _port_or_none(preferred)
    if p and p not in seen:
        seen.add(p)
        yield p
    start = p if p and PORT_MIN <= p <= PORT_MAX else PORT_MIN
    for p in list(range(start, PORT_MAX + 1)) + list(range(PORT_MIN, start)):
        if p not in seen:
            seen.add(p)
            yield p


def pick_free_port(preferred, exclude=()) -> int:
    for p in candidate_ports(preferred, exclude):
        if port_is_free(p):
            return p
    raise LocalizedError("no_free_port", lo=PORT_MIN, hi=PORT_MAX)


def bind_listen(preferred, exclude=(), pinned: bool = False) -> socket.socket:
    """Abre (bind + listen) el socket del servidor. Con pinned=True no prueba otros puertos."""
    ports = [preferred] if pinned else candidate_ports(preferred, exclude)
    last = None
    for p in ports:
        if port_answers(p, 0.2):
            continue
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            _socket_opts(s)
            s.bind(("127.0.0.1", p))
            s.listen(128)
            s.set_inheritable(False)
            return s
        except OSError as e:
            last = e
            s.close()
    if pinned:
        raise LocalizedError("pinned_port_busy", port=preferred)
    raise LocalizedError("no_free_port", lo=PORT_MIN, hi=PORT_MAX)


def http_json(url: str, timeout: float = 1.0):
    try:
        with LOCAL_HTTP.open(url, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception:
        return None


def is_wikipedia_server(port) -> bool:
    """¿Responde en ese puerto un mcp-wikipedia (nuevo o antiguo)?"""
    p = _port_or_none(port)
    if not p or not port_answers(p):
        return False
    h = http_json(f"http://127.0.0.1:{p}/health")
    return isinstance(h, dict) and (h.get("server") == "mcp-wikipedia" or "max_words_limit" in h)


# --------------------------------------------------------------------------- instancia única
class InstanceLock:
    """Bloqueo de fichero. El sistema lo libera al morir el proceso, aunque sea con SIGKILL o taskkill /F."""

    def __init__(self, path: Path):
        self.path = path
        self.fh = None

    def acquire(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fh = open(self.path, "a+")
        try:
            if IS_WINDOWS:
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            fh.close()
            return False
        self.fh = fh
        return True

    def release(self) -> None:
        if not self.fh:
            return
        try:
            if IS_WINDOWS:
                import msvcrt
                self.fh.seek(0)
                msvcrt.locking(self.fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.fh.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        self.fh.close()
        self.fh = None


# --------------------------------------------------------------------------- proceso kiwix
def _child_stdio():
    """El registro de kiwix-serve va al mismo sitio que el nuestro (stdout/stderr heredados)."""
    try:
        sys.stdout.fileno()
        sys.stderr.fileno()
        return None
    except (AttributeError, OSError, ValueError):
        return subprocess.DEVNULL


def kill_stale_kiwix() -> None:
    """Un taskkill /F o SIGKILL puede dejar un kiwix-serve de la vez anterior: se termina."""
    try:
        pid = int(KIWIX_PID_FILE.read_text().strip())
    except (OSError, ValueError):
        return
    try:
        import psutil
    except ImportError:
        psutil = None
    try:
        if psutil:
            proc = psutil.Process(pid)
            if "kiwix-serve" in (proc.name() or "").lower():
                log(t("log_stale_kiwix", pid=pid))
                proc.terminate()
                try:
                    proc.wait(5)
                except psutil.TimeoutExpired:
                    proc.kill()
    except Exception:
        pass
    try:
        KIWIX_PID_FILE.unlink()
    except OSError:
        pass


class KiwixProcess:
    def __init__(self, binary: str):
        self.binary = binary
        self.proc = None
        self.port = None
        self.zim = None
        self._lock = threading.RLock()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}" if self.port else ""

    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def start(self, zim: Path, port: int, timeout: float = 10.0) -> None:
        with self._lock:
            self.stop()
            args = [self.binary, "--address=127.0.0.1", f"--port={port}", str(zim)]
            kwargs = dict(stdin=subprocess.DEVNULL, cwd=str(ROOT))
            stdio = _child_stdio()
            if stdio is not None:
                kwargs.update(stdout=stdio, stderr=stdio)
            if IS_WINDOWS:
                # Sin ventana, pero en el mismo árbol: taskkill /T lo mata con nosotros.
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            # POSIX: mismo grupo de procesos (sin setsid ni start_new_session).
            log(f"▶ kiwix-serve :{port}  {zim.name}")
            self.proc = subprocess.Popen(args, **kwargs)
            self.port, self.zim = port, zim
            try:
                KIWIX_PID_FILE.write_text(str(self.proc.pid))
            except OSError:
                pass
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                code = self.proc.poll()
                if code is not None:
                    self.proc = None
                    raise LocalizedError("kiwix_exited", code=code)
                try:
                    LOCAL_HTTP.open(self.url + "/", timeout=1).close()
                    return
                except urllib.error.HTTPError:
                    return  # responde, aunque sea con un error HTTP
                except Exception:
                    time.sleep(0.25)
            self.stop()
            raise LocalizedError("kiwix_timeout", sec=f"{timeout:g}")

    def stop(self) -> None:
        with self._lock:
            proc, self.proc = self.proc, None
            if proc is None:
                return
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    try:
                        proc.wait(3)
                    except subprocess.TimeoutExpired:
                        pass
            try:
                KIWIX_PID_FILE.unlink()
            except OSError:
                pass
