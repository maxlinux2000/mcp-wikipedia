#!/usr/bin/env python3
"""
install.py — mcp-wikipedia installer for KASAII (Linux, macOS, Windows).

Usually run through install.sh / install-linux.sh / install-macos.sh / install-windows.bat.
It prepares the server for KASAII; it does not start it or create services (except with --service).
Messages follow KASAII_LANG (es, en, fr, it), then the system language, then English; --ui-lang forces one.

Examples:
  install ...                      install or update (asks which Wikipedia to download)
  install ... --lang es -y         Spanish Wikipedia, mini edition, no questions
  install ... --zim nopic          choose the edition: mini | nopic | maxi | none
  install ... --no-download        do not download any ZIM
  install ... --service            also create a service (only if you do NOT use KASAII)
  install ... --status             show what is installed
  install ... --uninstall [--keep-zim]
  install ... --no-browser         terminal only (by default a browser tab opens too)
Options: --ia-dir PATH (default $IA_DIR or ~/IA), --ui-lang es|en|fr|it, --gui, -n/--dry-run, -h
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))
import i18n  # noqa: E402  (solo biblioteca estándar)
from i18n import t  # noqa: E402


def _ui_lang_from_argv():
    """--ui-lang se lee antes que el resto: los textos de ayuda ya salen en ese idioma."""
    for i, a in enumerate(sys.argv):
        if a == "--ui-lang" and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
        if a.startswith("--ui-lang="):
            return a.split("=", 1)[1]
    return None


i18n.set_lang(_ui_lang_from_argv())  # KASAII_LANG → idioma del sistema → inglés

if sys.version_info < (3, 9):
    sys.exit(t("py_too_old"))

import zim_download  # noqa: E402  (solo biblioteca estándar)
from installer_ui import InstallerUI, has_display  # noqa: E402

FOLDER = "wikipedia"
LAUNCHER = "start-mcp-wikipedia"
ENV_NAME = "mcp-wikipedia.env"
TOKEN_ENV = "MCP_WIKIPEDIA_TOKEN"
IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")

# Servicios de versiones anteriores y el opcional de esta
LEGACY_UNITS = ["wikipedia-mcp.service", "kiwix-wiki.service"]
OWN_UNIT = "mcp-wikipedia.service"
MAC_LABELS = ["com.kasaii.mcp-wikipedia", "com.kasaii.kiwix-wiki"]
OWN_MAC_LABEL = "com.kasaii.mcp-wikipedia"
WIN_TASKS = ["KASAII mcp-wikipedia", "mcp-wikipedia", "kiwix-wiki"]
OWN_WIN_TASK = "KASAII mcp-wikipedia"

KIWIX_RELEASES = os.environ.get("KIWIX_TOOLS_MIRROR", "https://download.kiwix.org/release/kiwix-tools/")
COPY_ITEMS = ["src", f"{LAUNCHER}.sh", f"{LAUNCHER}.bat", "requirements.txt",
              "README.md", "README.es.md", "README.fr.md", "README.it.md",
              f"{ENV_NAME}.example"]
LEGACY_FILES = ["common.sh", "buscar_wiki.sh", "download_wikipedia.sh", "wikipedia_mcp_server.py",
                "install.sh"]

ASSUME_YES = False
DRY = False
STEPS = [t(k) for k in ("step_services", "step_copy", "step_config", "step_venv", "step_kiwix", "step_zim")]
UI = InstallerUI("mcp-wikipedia", STEPS)  # sin navegador hasta que main() decida


# --------------------------------------------------------------------------- utilidades
def say(msg=""):
    print(msg, flush=True)
    UI.log(str(msg))


def step(msg):
    say(f"==> {msg}")


def begin(i: int):
    UI.begin_step(i)
    say(f"==> {i + 1}/{len(UI.state['steps'])} {UI.state['steps'][i]['name']}")


def warn(msg):
    say(f"⚠️  {msg}")
    UI.mark_step("warn")


def die(msg, code=1):
    msg = i18n.render(msg)
    say(f"❌ {msg}")
    UI.finish(False, error=msg)
    sys.exit(code)


def confirm(question: str, default: bool = False, text: str = "") -> bool:
    if ASSUME_YES:
        return True
    return bool(UI.ask("confirm", question, text=text, default=default))


def progress_cb(label: str, stoppable: bool = False):
    return lambda done, total: UI.progress(label, done, total, stoppable)


def run(cmd, check=False, quiet=True, **kw):
    if DRY:
        say("   (dry-run) " + " ".join(map(str, cmd)))
        return subprocess.CompletedProcess(cmd, 0, "", "")
    kw.setdefault("stdout", subprocess.PIPE if quiet else None)
    kw.setdefault("stderr", subprocess.PIPE if quiet else None)
    try:
        return subprocess.run([str(c) for c in cmd], check=check, text=True, errors="replace", **kw)
    except FileNotFoundError:
        return subprocess.CompletedProcess(cmd, 127, "", t("not_found"))


def read_env(path: Path) -> dict:
    out = {}
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$", line)
            if m and not line.lstrip().startswith("#"):
                v = m.group(2)
                if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                    v = v[1:-1]
                out[m.group(1)] = v
    except OSError:
        pass
    return out


def update_env(path: Path, updates: dict) -> None:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    pending = dict(updates)
    out = []
    for line in lines:
        m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
        if m and not line.lstrip().startswith("#") and m.group(1) in pending:
            out.append(f"{m.group(1)}={pending.pop(m.group(1))}")
        else:
            out.append(line)
    out += [f"{k}={v}" for k, v in pending.items()]
    write_text(path, "\n".join(out).rstrip("\n") + "\n")


def write_text(path: Path, text: str) -> None:
    if DRY:
        say(t("dry_write", path=path))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name("." + path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def remove(path: Path) -> None:
    if not path.exists() and not path.is_symlink():
        return
    if DRY:
        say(t("dry_remove", path=path))
        return
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path, ignore_errors=True)
    else:
        try:
            path.unlink()
        except OSError as e:
            warn(t("remove_failed", path=path, err=e))


def venv_python(target: Path) -> Path:
    return target / ".venv" / ("Scripts/python.exe" if IS_WIN else "bin/python")


# --------------------------------------------------------------------------- servicios
def _systemd_user_dir() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "systemd" / "user"


def _unit_env(unit_file: Path) -> dict:
    """Lee Environment= de una unidad antigua, para pasarlo al .env."""
    env = {}
    try:
        for line in unit_file.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\s*Environment=\"?([A-Za-z_][A-Za-z0-9_]*)=(.*?)\"?\s*$", line)
            if m:
                env[m.group(1)] = m.group(2)
    except OSError:
        pass
    return env


def remove_services(keep_own: bool) -> dict:
    """Para y quita los servicios de versiones anteriores (y el propio, salvo keep_own).
    Devuelve las variables Environment= que tenían, para migrarlas."""
    migrated = {}
    if IS_LINUX and shutil.which("systemctl"):
        udir = _systemd_user_dir()
        units = LEGACY_UNITS + ([] if keep_own else [OWN_UNIT])
        changed = False
        for u in units:
            f = udir / u
            known = run(["systemctl", "--user", "cat", u]).returncode == 0
            if not f.exists() and not known:
                continue
            migrated.update(_unit_env(f))
            step(t("svc_disable", unit=u))
            run(["systemctl", "--user", "disable", "--now", u])
            remove(f)
            changed = True
        if changed:
            run(["systemctl", "--user", "daemon-reload"])
        for u in LEGACY_UNITS:
            if Path("/etc/systemd/system", u).exists():
                warn(t("svc_system_unit", path=f"/etc/systemd/system/{u}") + "\n"
                     f"     sudo systemctl disable --now {u} && sudo rm /etc/systemd/system/{u} "
                     "&& sudo systemctl daemon-reload")
    elif IS_MAC:
        uid = os.getuid()
        for label in MAC_LABELS:
            if keep_own and label == OWN_MAC_LABEL:
                continue
            plist = Path.home() / "Library" / "LaunchAgents" / f"{label}.plist"
            loaded = run(["launchctl", "print", f"gui/{uid}/{label}"]).returncode == 0
            if plist.exists() or loaded:
                step(t("svc_launchagent", label=label))
                run(["launchctl", "bootout", f"gui/{uid}/{label}"])
                remove(plist)
    elif IS_WIN:
        for task in WIN_TASKS:
            if keep_own and task == OWN_WIN_TASK:
                continue
            if run(["schtasks", "/Query", "/TN", task]).returncode == 0:
                step(t("svc_task", task=task))
                run(["schtasks", "/End", "/TN", task])
                run(["schtasks", "/Delete", "/TN", task, "/F"])
        startup = Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs/Startup"
        if startup.is_dir():
            for f in startup.iterdir():
                n = f.name.lower()
                if "mcp-wikipedia" in n or "kiwix-wiki" in n:
                    step(t("svc_startup", name=f.name))
                    remove(f)
    return migrated


def create_service(target: Path, logs: Path) -> None:
    """--service: para quien use el servidor SIN KASAII."""
    sh = target / f"{LAUNCHER}.sh"
    if IS_LINUX:
        udir = _systemd_user_dir()
        unit = udir / OWN_UNIT
        write_text(unit, f"""[Unit]
Description=MCP Wikipedia (sin KASAII)
After=network.target

[Service]
Type=simple
WorkingDirectory={target}
ExecStart=/bin/sh {sh}
Restart=on-failure
RestartSec=5
KillMode=control-group

[Install]
WantedBy=default.target
""")
        run(["systemctl", "--user", "daemon-reload"])
        r = run(["systemctl", "--user", "enable", "--now", OWN_UNIT])
        say(t("svc_created", name=OWN_UNIT) if r.returncode == 0 else f"   ⚠️ systemctl: {r.stderr.strip()}")
    elif IS_MAC:
        plist = Path.home() / "Library" / "LaunchAgents" / f"{OWN_MAC_LABEL}.plist"
        log = logs / "mcp-wikipedia.log"
        write_text(plist, f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>{OWN_MAC_LABEL}</string>
  <key>ProgramArguments</key><array><string>/bin/sh</string><string>{sh}</string></array>
  <key>WorkingDirectory</key><string>{target}</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
  <key>StandardOutPath</key><string>{log}</string>
  <key>StandardErrorPath</key><string>{log}</string>
</dict></plist>
""")
        r = run(["launchctl", "bootstrap", f"gui/{os.getuid()}", str(plist)])
        say(f"   ✅ LaunchAgent {OWN_MAC_LABEL}" if r.returncode == 0 else f"   ⚠️ launchctl: {r.stderr.strip()}")
    elif IS_WIN:
        pyw = target / ".venv" / "Scripts" / "pythonw.exe"
        tr = f'"{pyw}" -X utf8 "{target / "src" / "server.py"}"'
        r = run(["schtasks", "/Create", "/F", "/SC", "ONLOGON", "/RL", "LIMITED", "/TN", OWN_WIN_TASK, "/TR", tr])
        if r.returncode == 0:
            run(["schtasks", "/Run", "/TN", OWN_WIN_TASK])
            say(t("svc_task_created", task=OWN_WIN_TASK, log=target / "logs" / "server.log"))
        else:
            say(f"   ⚠️ schtasks: {(r.stderr or r.stdout).strip()}")


def list_services() -> list:
    found = []
    if IS_LINUX and shutil.which("systemctl"):
        for u in LEGACY_UNITS + [OWN_UNIT]:
            if run(["systemctl", "--user", "cat", u]).returncode == 0:
                st = run(["systemctl", "--user", "is-active", u]).stdout.strip()
                found.append(f"systemd --user {u} ({st})")
    elif IS_MAC:
        for label in MAC_LABELS:
            if (Path.home() / "Library/LaunchAgents" / f"{label}.plist").exists():
                found.append(f"LaunchAgent {label}")
    elif IS_WIN:
        for task in WIN_TASKS:
            if run(["schtasks", "/Query", "/TN", task]).returncode == 0:
                found.append(t("svc_task_listed", task=task))
    return found


# --------------------------------------------------------------------------- kiwix-serve
def kiwix_platform_keys() -> list:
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


def find_kiwix(target: Path, env: dict):
    exe = "kiwix-serve.exe" if IS_WIN else "kiwix-serve"
    cands = []
    if env.get("KIWIX_SERVE"):
        cands.append(Path(os.path.expanduser(env["KIWIX_SERVE"])))
    cands.append(target / "bin" / exe)
    w = shutil.which("kiwix-serve")
    if w:
        cands.append(Path(w))
    if not IS_WIN:
        cands += [Path(d) / "kiwix-serve" for d in ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/snap/bin")]
    for c in cands:
        if c.is_file() and os.access(c, os.X_OK):
            return c
    return None


def download_kiwix(target: Path):
    keys = kiwix_platform_keys()
    if not keys:
        warn(t("kiwix_no_binaries", system=f"{platform.system()} {platform.machine()}"))
        return None
    try:
        with zim_download._open(KIWIX_RELEASES, timeout=30) as r:
            listing = r.read().decode("utf-8", "replace")
    except Exception as e:
        warn(t("read_failed", url=KIWIX_RELEASES, err=e))
        listing = ""
    url = None
    for key in keys:
        found = {}
        for m in re.finditer(rf"kiwix-tools_{re.escape(key)}-(\d[\w.\-]*?)\.(tar\.gz|zip)\b", listing):
            found[m.group(1)] = m.group(0)
        if found:
            url = KIWIX_RELEASES + found[max(found, key=_version_key)]
            break
        if not listing:  # sin listado: enlace sin versión (apunta a la última)
            url = KIWIX_RELEASES + f"kiwix-tools_{key}.{'zip' if IS_WIN else 'tar.gz'}"
            break
    if not url:
        warn(t("kiwix_no_package"))
        return None
    step(t("kiwix_downloading", name=url.rsplit("/", 1)[-1]))
    if DRY:
        return None
    bindir = target / "bin"
    bindir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        arch = Path(td) / url.rsplit("/", 1)[-1]
        try:
            zim_download.download(url, arch, progress_cb(t("progress_kiwix")))
        except Exception as e:
            UI.clear_progress()
            warn(t("download_failed", err=i18n.render(e)))
            return None
        UI.clear_progress()
        # verificación opcional con el .sha256 publicado
        try:
            with zim_download._open(url + ".sha256", timeout=15) as r:
                expected = r.read().decode().split()[0].lower()
            got = hashlib.sha256(arch.read_bytes()).hexdigest()
            if expected != got:
                warn(t("sha_mismatch"))
                return None
            say(t("sha_ok"))
        except Exception:
            pass
        wanted = re.compile(r"^(kiwix-serve(\.exe)?|.*\.dll)$", re.I)
        n = 0
        if arch.name.endswith(".zip"):
            with zipfile.ZipFile(arch) as z:
                for info in z.infolist():
                    name = Path(info.filename).name
                    if not info.is_dir() and wanted.match(name):
                        (bindir / name).write_bytes(z.read(info))
                        n += 1
        else:
            with tarfile.open(arch) as tf:
                for mem in tf.getmembers():
                    name = Path(mem.name).name
                    if mem.isfile() and wanted.match(name):
                        f = tf.extractfile(mem)
                        (bindir / name).write_bytes(f.read())
                        n += 1
        if not n:
            warn(t("kiwix_no_exe"))
            return None
    exe = bindir / ("kiwix-serve.exe" if IS_WIN else "kiwix-serve")
    if not IS_WIN:
        exe.chmod(0o755)
    return exe if exe.exists() else None


def kiwix_version(exe: Path) -> str:
    for flag in ("--version", "-V"):
        r = run([exe, flag], timeout=15)
        out = (r.stdout or r.stderr or "").strip().splitlines()
        if r.returncode == 0 and out:
            return out[0]
    return ""


# --------------------------------------------------------------------------- pasos
def migrate_config(target: Path, args, unit_env: dict) -> None:
    env_file = target / ENV_NAME
    existed = env_file.exists()
    if not existed:
        template = (HERE / f"{ENV_NAME}.example").read_text(encoding="utf-8")
        write_text(env_file, template)
    current = read_env(env_file) if not DRY or existed else {}
    updates = {}

    # 1) claves que antes estaban en mcp.json
    mcp = target / "mcp.json"
    data = {}
    try:
        data = json.loads(mcp.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    legacy = {"wiki_lang": "WIKI_LANG", "default_max_words": "DEFAULT_MAX_WORDS", "max_words_limit": "MAX_WORDS_LIMIT"}
    for jk, ek in legacy.items():
        if data.get(jk) not in (None, "") and (not existed or not current.get(ek)):
            updates[ek] = str(data[jk])
    # 2) Environment= de las unidades systemd antiguas
    for k in ("DEFAULT_MAX_WORDS", "MAX_WORDS_LIMIT", "MCP_TIMEOUT"):
        if unit_env.get(k) and (not existed or not current.get(k)) and k not in updates:
            updates[k] = unit_env[k]
    # 3) token antiguo (mcp.env con MCP_TOKEN)
    old_env = read_env(target / "mcp.env")
    if old_env.get("MCP_TOKEN") and not current.get(TOKEN_ENV):
        updates[TOKEN_ENV] = old_env["MCP_TOKEN"]
    # 4) lo pedido explícitamente
    if args.lang:
        updates["WIKI_LANG"] = args.lang
    if updates:
        update_env(env_file, updates)
        say(f"   {ENV_NAME}: " + ", ".join(f"{k}={'***' if k == TOKEN_ENV else v}" for k, v in updates.items()))

    # limpiar mcp.json de claves antiguas (el servidor lo reescribe en cada arranque)
    if data:
        for jk in list(legacy) + ["schema"]:
            data.pop(jk, None)
        auth = data.get("auth")
        if isinstance(auth, dict) and (auth.get("type") != "bearer" or "token_file" in auth):
            data.pop("auth", None)  # formato antiguo; el servidor lo reescribe si hay token
        write_text(mcp, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    if old_env:
        remove(target / "mcp.env")


def copy_files(target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for item in COPY_ITEMS:
        src = HERE / item
        if not src.exists():
            continue
        dst = target / item
        if DRY:
            say(t("dry_copy", item=item))
            continue
        if src.is_dir():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        else:
            shutil.copy2(src, dst)
    if not IS_WIN and not DRY:
        (target / f"{LAUNCHER}.sh").chmod(0o755)
    # restos de la versión anterior (bash + systemd)
    for name in LEGACY_FILES:
        remove(target / name)
    for f in target.glob("buscar_wiki_*.sh"):
        remove(f)
    if (target / "venv").is_dir():
        say(t("old_venv"))
        remove(target / "venv")


def make_venv(target: Path) -> None:
    py = venv_python(target)
    if DRY:
        say(t("dry_venv"))
        return
    if py.exists() and run([py, "-c", "import sys"]).returncode != 0:
        remove(target / ".venv")
    if not py.exists():
        r = run([sys.executable, "-m", "venv", target / ".venv"])
        if r.returncode != 0:
            hint = " (Debian/Ubuntu: sudo apt install python3-venv)" if IS_LINUX else ""
            die(t("venv_failed", hint=hint, err=r.stderr.strip()))
    UI.busy(t("busy_pip"))
    run([py, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--upgrade", "pip"])
    proc = subprocess.Popen([str(py), "-m", "pip", "install", "--disable-pip-version-check", "--progress-bar", "off",
                             "-r", str(target / "requirements.txt")],
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                            errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    for line in proc.stdout:
        line = line.rstrip()
        if line and not line.startswith("Requirement already satisfied"):
            say("   " + line)
    UI.clear_progress()
    if proc.wait() != 0:
        die(t("pip_failed"))
    say(t("venv_ok"))


def ensure_kiwix(target: Path, args) -> None:
    env_file = target / ENV_NAME
    env = read_env(env_file)
    exe = None if args.download_kiwix else find_kiwix(target, env)
    if exe is None:
        exe = download_kiwix(target)
    if exe is None:
        if DRY:
            return
        warn(t("kiwix_missing"))
        if IS_LINUX:
            say(t("kiwix_hint_apt"))
        say(t("kiwix_hint_manual", url=KIWIX_RELEASES, dir=target / "bin"))
        say(t("kiwix_hint_env", file=env_file.name))
        return
    ver = kiwix_version(exe)
    say(f"   ✅ kiwix-serve: {exe}" + (f"  ({ver})" if ver else ""))
    inside = target / "bin"
    try:
        is_local = exe.resolve().is_relative_to(inside.resolve())  # py3.9+
    except AttributeError:
        is_local = str(exe.resolve()).startswith(str(inside.resolve()))
    # Fuera de bin/: se guarda la ruta absoluta, porque un programa abierto desde el
    # escritorio (KASAII) no hereda el PATH de la terminal (p. ej. /opt/homebrew/bin).
    if not is_local and env.get("KIWIX_SERVE") != str(exe):
        update_env(env_file, {"KIWIX_SERVE": str(exe)})
    elif is_local and env.get("KIWIX_SERVE"):
        update_env(env_file, {"KIWIX_SERVE": ""})  # el de bin/ tiene prioridad


def zim_dir_for(target: Path) -> Path:
    env = read_env(target / ENV_NAME)
    d = Path(os.path.expanduser(env["WIKI_ZIM_DIR"])) if env.get("WIKI_ZIM_DIR") else target / "zim"
    return d if d.is_absolute() else target / d


# Cada idioma con su propio nombre: se entiende sea cual sea el idioma de los mensajes
LANG_SUGGESTIONS = [["es", "es · español"], ["en", "en · English"], ["fr", "fr · français"], ["it", "it · italiano"],
                    ["ca", "ca · català"], ["eu", "eu · euskara"], ["gl", "gl · galego"], ["de", "de · Deutsch"],
                    ["pt", "pt · português"]]


def default_lang(target: Path, args) -> str:
    if args.lang:
        return args.lang
    env = read_env(target / ENV_NAME)
    if env.get("WIKI_LANG"):
        return env["WIKI_LANG"].lower()
    try:
        old = json.loads((target / "mcp.json").read_text(encoding="utf-8")).get("wiki_lang")
        if old:
            return str(old).lower()
    except (OSError, ValueError):
        pass
    return i18n.current()  # instalación nueva: la Wikipedia en el idioma de KASAII


def ask_lang(default: str, title: str | None = None, text: str | None = None) -> str:
    while True:
        lang = str(UI.ask("text", title or t("ask_wiki_lang"), text=text or t("ask_wiki_lang_text"), default=default,
                          suggestions=LANG_SUGGESTIONS, placeholder="es")).strip().lower()
        if re.fullmatch(r"[a-z][a-z0-9\-]{0,15}", lang) or lang == "":
            return lang
        say("   " + t("invalid_lang", lang=repr(lang)))


def plan_zim(target: Path, args, interactive: bool):
    """Pregunta qué Wikipedia descargar (al principio, para que el resto vaya solo). Devuelve el item o None."""
    lang = args.lang or default_lang(target, args)
    if args.no_download or args.zim == "none":
        return None
    while True:
        have = sorted(zim_dir_for(target).glob(f"wikipedia_{lang}_*.zim"))
        if have:
            say(t("zim_have", lang=lang, file=have[-1].name))
            return None
        mirror = (read_env(target / ENV_NAME).get("WIKI_ZIM_MIRROR") or os.environ.get("WIKI_ZIM_MIRROR")
                  or zim_download.DEFAULT_MIRROR)
        UI.busy(t("busy_listing", lang=lang))
        try:
            avail = zim_download.list_available(lang, mirror)
        except Exception as e:
            UI.clear_progress()
            warn(t("zim_listing_failed", url=mirror, err=e))
            return None
        UI.clear_progress()
        if avail:
            break
        if not interactive:
            warn(t("zim_none_lang", lang=lang))
            return None
        lang = ask_lang("", title=t("ask_other_lang", lang=lang), text=t("ask_other_lang_text"))
        if not lang:
            return None
        args.lang = lang
    by = {a["flavour"]: a for a in avail}
    choice = args.zim
    if not choice:
        if not interactive:
            choice = "mini" if "mini" in by else avail[0]["flavour"]
        else:
            options = [{"value": a["flavour"], "label": f"{a['flavour']} · {a['date']}",
                        "description": zim_download.flavour_description(a["flavour"]), "size": a["size"]} for a in avail]
            options.append({"value": "none", "label": t("opt_none"), "description": t("opt_none_desc"), "size": 0})
            choice = UI.ask("choice", t("ask_zim"), text=t("ask_zim_text", lang=lang),
                            options=options, default="mini" if "mini" in by else avail[0]["flavour"])
    if choice == "none":
        return None
    if choice not in by:
        warn(t("zim_no_variant", v=choice, lang=lang))
        return None
    return by[choice]


def download_zim(target: Path, item) -> None:
    zim_dir = zim_dir_for(target)
    if item is None:
        lang = read_env(target / ENV_NAME).get("WIKI_LANG", "en")
        have = sorted(zim_dir.glob(f"wikipedia_{lang}_*.zim")) if zim_dir.exists() else []
        if have:
            say(t("zim_ok", file=have[-1].name))
        else:
            warn(t("zim_missing", lang=lang))
        return
    if DRY:
        say(t("dry_download", file=item["file"]))
        return
    zim_dir.mkdir(parents=True, exist_ok=True)
    say(t("zim_downloading", file=item["file"]))
    UI.cancel_download.clear()
    try:
        zim_download.download(item["url"], zim_dir / item["file"],
                              progress_cb(t("progress_file", file=item["file"]), stoppable=True), UI.cancel_download)
        UI.clear_progress()
        say(t("zim_ok", file=item["file"]))
        update_env(target / ENV_NAME, {"WIKI_ZIM": item["file"]})
    except (KeyboardInterrupt, InterruptedError):
        UI.clear_progress()
        warn(t("zim_stopped"))
    except Exception as e:
        UI.clear_progress()
        warn(t("zim_failed", err=i18n.render(e)))


# --------------------------------------------------------------------------- modos
def do_status(target: Path) -> None:
    yes, no = t("yes"), t("no").upper()
    say(f"{t('st_folder')}: {target} {t('st_exists') if target.exists() else t('st_not_installed')}")
    if not target.exists():
        return
    say(f"{t('st_launcher')}: {yes if (target / (LAUNCHER + ('.bat' if IS_WIN else '.sh'))).exists() else no}")
    say(f".venv: {yes if venv_python(target).exists() else no}")
    env = read_env(target / ENV_NAME)
    k = find_kiwix(target, env)
    say(f"kiwix: {k or t('not_found')}")
    zims = sorted((target / "zim").glob("*.zim"))
    say("ZIM: " + (", ".join(z.name for z in zims) or t("none")))
    try:
        data = json.loads((target / "mcp.json").read_text(encoding="utf-8"))
        say(f"mcp.json: url={data.get('url')}  web_url={data.get('web_url')}  enabled={data.get('enabled', True)}")
    except (OSError, ValueError):
        say("mcp.json: " + t("st_mcp_pending"))
    svcs = list_services()
    say(f"{t('st_services')}: " + ("; ".join(svcs) if svcs else t("none") + " ✅"))


def do_uninstall(target: Path, keep_zim: bool) -> None:
    say(t("un_will_delete", target=target, extra=t("un_keep_zim") if keep_zim else t("un_with_zim")))
    if not confirm(t("ask_continue")):
        return
    remove_services(keep_own=False)
    if target.exists():
        if keep_zim:
            for p in target.iterdir():
                if p.name != "zim":
                    remove(p)
        else:
            remove(target)
    say(t("uninstalled"))


def main() -> int:
    global ASSUME_YES, DRY, UI
    ap = argparse.ArgumentParser(description=t("arg_description"),
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--ia-dir")
    ap.add_argument("--lang", help=t("arg_lang"))
    ap.add_argument("--ui-lang", choices=list(i18n.SUPPORTED), help=t("arg_ui_lang"))
    ap.add_argument("--zim", choices=["mini", "nopic", "maxi", "none"], help=t("arg_zim"))
    ap.add_argument("--no-download", action="store_true", help=t("arg_no_download"))
    ap.add_argument("--download-kiwix", action="store_true", help=t("arg_download_kiwix"))
    ap.add_argument("--service", action="store_true", help=t("arg_service"))
    ap.add_argument("--no-service", "--no-services", action="store_true", help=t("arg_no_service"))
    ap.add_argument("-y", "--yes", action="store_true", help=t("arg_yes"))
    ap.add_argument("--no-browser", "--terminal", action="store_true", help=t("arg_no_browser"))
    ap.add_argument("--gui", action="store_true", help=t("arg_gui"))
    ap.add_argument("-n", "--dry-run", action="store_true")
    ap.add_argument("--status", action="store_true", help=t("arg_status"))
    ap.add_argument("--uninstall", action="store_true", help=t("arg_uninstall"))
    ap.add_argument("--keep-zim", action="store_true", help=t("arg_keep_zim"))
    ap.add_argument("--purge", action="store_true", help=argparse.SUPPRESS)  # antiguo; ahora es el comportamiento normal
    args = ap.parse_args()
    ASSUME_YES, DRY = args.yes, args.dry_run
    if args.lang:
        args.lang = args.lang.strip().lower()
        if not re.fullmatch(r"[a-z][a-z0-9\-]{0,15}", args.lang):
            die(t("invalid_lang", lang=args.lang))

    if not IS_WIN and hasattr(os, "geteuid") and os.geteuid() == 0:
        die(t("not_root"))

    ia_dir = Path(os.path.expanduser(args.ia_dir or os.environ.get("IA_DIR") or "~/IA")).resolve()
    target = ia_dir / "MCP" / FOLDER
    logs = ia_dir / "logs"

    if args.status:
        do_status(target)
        return 0
    if args.uninstall:
        do_uninstall(target, args.keep_zim)
        return 0

    sysname = "Windows" if IS_WIN else "macOS" if IS_MAC else "Linux"
    tty = bool(sys.stdin) and sys.stdin.isatty()
    interactive = not ASSUME_YES and (tty or args.gui)
    use_browser = args.gui or (interactive and not args.no_browser and has_display())
    steps = STEPS + ([t("step_service")] if args.service else [])
    UI = InstallerUI("mcp-wikipedia", steps, browser=use_browser)
    UI.set_info(system=f"{sysname} · Python {platform.python_version()}", target=str(target))

    say("======================================================")
    say(t("h_title", system=sysname))
    say("======================================================")
    say(f" {t('h_target')}: {target}")
    say(f" Python: {sys.executable} ({platform.python_version()})")
    say(f" {t('h_service')}: {t('h_service_yes') if args.service else t('h_service_no')}")
    say("======================================================")
    if HERE.resolve() == target.resolve():
        die(t("run_from_download"))
    UI.start()

    try:
        # ---- preguntas, todas al principio: después todo va solo
        if not confirm(t("ask_install"), default=True, text=t("ask_install_text", target=target)):
            say(t("install_cancelled"))
            UI.finish(False, error=t("install_cancelled"))
            return 0
        if interactive and not args.lang and not args.no_download and args.zim != "none":
            args.lang = ask_lang(default_lang(target, args)) or default_lang(target, args)
        # sin preguntar: el idioma ya configurado o, en una instalación nueva, el de KASAII
        args.lang = args.lang or default_lang(target, args)
        zim_item = plan_zim(target, args, interactive)

        # ---- pasos
        begin(0)
        unit_env = remove_services(keep_own=args.service)
        begin(1)
        copy_files(target)
        if not DRY:
            logs.mkdir(parents=True, exist_ok=True)
        begin(2)
        migrate_config(target, args, unit_env)
        begin(3)
        make_venv(target)
        begin(4)
        ensure_kiwix(target, args)
        begin(5)
        download_zim(target, zim_item)
        if args.service:
            begin(6)
            create_service(target, logs)
        UI.begin_step(len(steps))  # cierra el último paso

        launcher = f"{target}\\{LAUNCHER}.bat" if IS_WIN else f"{target}/{LAUNCHER}.sh"
        summary = [t("sum_installed", target=target)]
        summary.append(t("sum_service") if args.service else t("sum_open"))
        summary += [t("sum_webui"), t("sum_manual", launcher=launcher)]
        say("")
        say("======================================================")
        for line in summary:
            say(" ✅ " + line if line is summary[0] else "    " + line)
        say("======================================================")
        UI.finish(True, summary)
        return 0
    except KeyboardInterrupt:
        say("\n" + t("cancelled"))
        UI.finish(False, error=t("cancelled_ctrlc"))
        return 130


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        say("\n" + t("cancelled"))
        sys.exit(130)
