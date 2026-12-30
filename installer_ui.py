# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
"""
installer_ui.py — interfaz web del instalador de mcp-wikipedia (solo biblioteca estándar).

Abre una pestaña del navegador por defecto en http://127.0.0.1:<puerto> (> 10000, el primero libre)
con las mismas preguntas que la terminal, el avance de los pasos y una barra de progreso.
Cada pregunta se puede contestar en la terminal o en el navegador: vale la primera respuesta.
"""
from __future__ import annotations

import json
import os
import queue
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from i18n import t  # noqa: E402
import i18n  # noqa: E402

HTML = Path(__file__).resolve().with_name("installer_ui.html")
# 10080 está en la lista de puertos que bloquean Chrome y Firefox (ERR_UNSAFE_PORT)
PORT_RANGE = [p for p in range(10090, 11000)]
IS_WIN = os.name == "nt"
IS_MAC = sys.platform == "darwin"


def _dec(text: str) -> str:
    """Coma decimal en es, fr, it y de; punto en en."""
    return text.replace(".", ",") if i18n.current() in ("es", "fr", "it", "de") else text


def human(n: float) -> str:
    n = float(n or 0)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if n < 1024 or unit == "TiB":
            return f"{int(n)} B" if unit == "B" else _dec(f"{n:.1f} {unit}")
        n /= 1024
    return str(n)


def duration(sec: float) -> str:
    sec = int(sec)
    if sec < 60:
        return f"{sec} s"
    if sec < 3600:
        return f"{sec // 60} min {sec % 60:02d} s"
    return f"{sec // 3600} h {sec % 3600 // 60:02d} min"


def has_display() -> bool:
    if IS_WIN or IS_MAC:
        return True
    return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = not IS_WIN  # en Windows SO_REUSEADDR permite robar puertos


class InstallerUI:
    def __init__(self, title: str, steps: list, browser: bool = False):
        self.lock = threading.RLock()
        self.state = {
            "title": title, "info": {}, "steps": [{"name": s, "status": "pending"} for s in steps],
            "question": None, "progress": None, "log": [], "done": False, "ok": None,
            "summary": [], "error": "", "lang": i18n.current(),
        }
        self.token = secrets.token_urlsafe(16)
        self.q = queue.Queue()
        self.cancel_download = threading.Event()
        self.want_browser = browser
        self.tty = bool(sys.stdin) and sys.stdin.isatty()
        self.server = None
        self.url = ""
        self.last_poll = 0.0
        self.polls_after_done = 0
        self._qid = 0
        self._cur = -1
        self._reader = None
        self._samples = []
        self._term_progress = False
        self._finished = False
        self.browser_ok = False  # pestaña abierta: las preguntas se hacen solo allí

    # ------------------------------------------------------------------ servidor
    def start(self) -> None:
        if not self.want_browser:
            return
        ui = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _ok_host(self):
                host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()
                return host in ("127.0.0.1", "localhost")

            def _send(self, code, body=b"", ctype="application/json; charset=utf-8"):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if not self._ok_host():
                    return self._send(403)
                path = urlparse(self.path).path
                if path == "/":
                    return self._send(200, HTML.read_bytes(), "text/html; charset=utf-8")
                m = re.fullmatch(r"/i18n/(" + "|".join(i18n.SUPPORTED) + r")\.json", path)
                if m:  # textos de la página: claves inst.* de src/i18n/<idioma>.json
                    data = {k[5:]: v for k, v in i18n.messages(m.group(1)).items() if k.startswith("inst.")}
                    return self._send(200, json.dumps(data, ensure_ascii=False).encode())
                if path == "/state":
                    if self.headers.get("X-Install-Token") != ui.token:
                        return self._send(403)
                    ui.last_poll = time.monotonic()
                    with ui.lock:
                        if ui.state["done"]:
                            ui.polls_after_done += 1
                        body = json.dumps(ui.state, ensure_ascii=False).encode()
                    return self._send(200, body)
                return self._send(404)

            def do_POST(self):
                if not self._ok_host() or self.headers.get("X-Install-Token") != ui.token:
                    return self._send(403)
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                    data = json.loads(self.rfile.read(min(n, 65536)) or b"{}")
                except (ValueError, OSError):
                    return self._send(400)
                path = urlparse(self.path).path
                if path == "/answer":
                    ui.q.put(("web", data.get("id"), data.get("value")))
                elif path == "/stop-download":
                    ui.cancel_download.set()
                else:
                    return self._send(404)
                return self._send(200, b'{"ok":true}')

        for port in PORT_RANGE:
            try:
                self.server = _Server(("127.0.0.1", port), H)
                break
            except OSError:
                continue
        if not self.server:
            print(t("ui_no_port"), flush=True)
            return
        threading.Thread(target=self.server.serve_forever, name="installer-ui", daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/?t={self.token}"
        print(t("ui_browser_url", url=self.url), flush=True)
        self.browser_ok = self._open_browser(self.url)
        if self.browser_ok:
            print(t("ui_answer_there"), flush=True)
        else:
            print(t("ui_browser_failed"), flush=True)

    def _open_browser(self, url: str) -> bool:
        """Abre el navegador por defecto. Devuelve False si no hay forma de abrirlo."""
        try:
            if IS_WIN:
                os.startfile(url)  # navegador por defecto
                return True
            if IS_MAC:
                return subprocess.run(["open", url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL, timeout=15).returncode == 0
            if shutil.which("xdg-open"):
                subprocess.Popen(["xdg-open", url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, start_new_session=True)
                return True
            return bool(webbrowser.open(url, new=2))
        except Exception:
            return False

    def stop(self) -> None:
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    # ------------------------------------------------------------------ estado
    def set_info(self, **info) -> None:
        with self.lock:
            self.state["info"].update(info)

    def log(self, line: str) -> None:
        with self.lock:
            log = self.state["log"]
            log.append(line)
            del log[:-300]

    def begin_step(self, i: int) -> None:
        with self.lock:
            steps = self.state["steps"]
            if 0 <= self._cur < len(steps) and steps[self._cur]["status"] == "running":
                steps[self._cur]["status"] = "done"
            self._cur = i
            if 0 <= i < len(steps):
                steps[i]["status"] = "running"

    def mark_step(self, status: str) -> None:
        with self.lock:
            steps = self.state["steps"]
            if 0 <= self._cur < len(steps) and steps[self._cur]["status"] in ("running", "warn"):
                if status != "warn" or steps[self._cur]["status"] == "running":
                    steps[self._cur]["status"] = status

    # ------------------------------------------------------------------ progreso
    def busy(self, label: str) -> None:
        """Tarea sin tamaño conocido: barra animada y tiempo transcurrido."""
        with self.lock:
            self.state["progress"] = {"label": label, "done": 0, "total": 0, "speed": 0, "eta": 0,
                                      "started": time.time(), "busy": True, "stoppable": False}

    def progress(self, label: str, done: int, total: int, stoppable: bool = False) -> None:
        now = time.monotonic()
        self._samples.append((now, done))
        while len(self._samples) > 2 and now - self._samples[0][0] > 6:
            self._samples.pop(0)
        t0, d0 = self._samples[0]
        speed = (done - d0) / (now - t0) if now - t0 > 0.5 else 0
        eta = (total - done) / speed if speed > 0 and total else 0
        with self.lock:
            prev = self.state["progress"] or {}
            started = prev.get("started") if prev.get("label") == label else time.time()
            self.state["progress"] = {"label": label, "done": done, "total": total, "speed": speed, "eta": eta,
                                      "started": started, "busy": False, "stoppable": stoppable}
        if self.tty:
            width = 24
            if total:
                frac = min(done / total, 1)
                bar = "█" * int(frac * width) + "░" * (width - int(frac * width))
                line = (f"\r   {bar} {_dec(f'{frac * 100:5.1f}')} %  "
                        + t("ui_bar", done=human(done), total=human(total), left=human(total - done)))
            else:
                line = "\r   " + t("ui_downloaded", size=human(done))
            if speed:
                line += f" · {human(speed)}/s"
            if eta:
                line += f" · ~{duration(eta)}"
            sys.stdout.write(line.ljust(100)[:120])
            sys.stdout.flush()
            self._term_progress = True

    def clear_progress(self) -> None:
        self._samples = []
        with self.lock:
            self.state["progress"] = None
        if self._term_progress:
            sys.stdout.write("\n")
            sys.stdout.flush()
            self._term_progress = False

    # ------------------------------------------------------------------ preguntas
    def _ensure_reader(self) -> None:
        if self._reader or not self.tty:
            return

        def read():
            while True:
                try:
                    line = sys.stdin.readline()
                except (OSError, ValueError):
                    line = ""
                if not line:
                    self.q.put(("tty", None, None))
                    return
                self.q.put(("tty", None, line.rstrip("\r\n")))

        self._reader = threading.Thread(target=read, name="stdin", daemon=True)
        self._reader.start()

    @staticmethod
    def _prompt(q: dict) -> str:
        if q["kind"] == "confirm":
            return f"{q['title']} [{t('ui_yes_default') if q['default'] else t('ui_no_default')}] "
        if q["kind"] == "choice":
            lines = []
            for i, o in enumerate(q["options"], 1):
                extra = f"  {human(o['size']):>10}" if o.get("size") else ""
                desc = f"  — {o['description']}" if o.get("description") else ""
                lines.append(f"   {i}) {o['label']}{extra}{desc}")
            return f"{q['title']}\n" + "\n".join(lines) + "\n" + t("ui_choose")
        return f"{q['title']} [{q.get('default') or ''}]: "

    @staticmethod
    def _parse(q: dict, raw, from_web: bool):
        kind, default = q["kind"], q.get("default")
        if kind == "confirm":
            if from_web:
                return True, bool(raw)
            s = (raw or "").strip().lower()
            if not s:
                return True, bool(default)
            if s[0] in "syoj":  # sí / yes / oui / sì / ja
                return True, True
            if s[0] == "n":
                return True, False
            return False, None
        if kind == "choice":
            values = [o["value"] for o in q["options"]]
            s = str(raw if raw is not None else "").strip().lower()
            if not s and default in values:
                return True, default
            if s in values:
                return True, s
            if s.isdigit() and 0 < int(s) <= len(values):
                return True, values[int(s) - 1]
            return False, None
        s = str(raw if raw is not None else "").strip()
        return True, s or (default or "")

    def ask(self, kind: str, title: str, text: str = "", options=None, default=None,
            suggestions=None, placeholder: str = ""):
        """kind: confirm | choice | text. Devuelve la respuesta (o el valor por defecto sin nadie que conteste)."""
        if not self.tty and not self.server:
            return default
        with self.lock:
            self._qid += 1
            qid = self._qid
            q = {"id": qid, "kind": kind, "title": title, "text": text, "options": options or [],
                 "default": default, "suggestions": suggestions or [], "placeholder": placeholder}
            self.state["question"] = q
        while True:  # descarta respuestas viejas
            try:
                self.q.get_nowait()
            except queue.Empty:
                break
        use_tty = self.tty and not self.browser_ok
        if self.browser_ok:
            print(t("ui_waiting", title=title), flush=True)
        elif use_tty:
            if text:
                print(f"   {text}", flush=True)
            sys.stdout.write(self._prompt(q))
            sys.stdout.flush()
            self._ensure_reader()
        while True:
            try:  # espera corta: en Windows un get() sin límite no deja actuar a Ctrl+C
                src, rid, raw = self.q.get(timeout=0.5)
            except queue.Empty:
                continue
            if src == "web":
                if rid != qid:
                    continue
                ok, value = self._parse(q, raw, True)
                if ok:
                    print(f"   → {self._label(q, value)}", flush=True)
                    break
            elif src == "tty" and use_tty:
                if raw is None:  # fin de la entrada estándar
                    if not self.server:
                        value = default
                        break
                    continue
                ok, value = self._parse(q, raw, False)
                if ok:
                    break
                sys.stdout.write(self._prompt(q))
                sys.stdout.flush()
        with self.lock:
            self.state["question"] = None
        self.log(f"{title} → {self._label(q, value)}")
        return value

    @staticmethod
    def _label(q: dict, value) -> str:
        if q["kind"] == "confirm":
            return t("yes") if value else t("no")
        if q["kind"] == "choice":
            for o in q["options"]:
                if o["value"] == value:
                    return o["label"]
        return str(value)

    # ------------------------------------------------------------------ final
    def finish(self, ok: bool, summary=None, error: str = "") -> None:
        if self._finished:
            return
        self._finished = True
        self.clear_progress()
        with self.lock:
            steps = self.state["steps"]
            if 0 <= self._cur < len(steps) and steps[self._cur]["status"] == "running":
                steps[self._cur]["status"] = "done" if ok else "error"
            self.state.update(done=True, ok=ok, summary=summary or [], error=error, question=None)
        # deja que la pestaña recoja el estado final antes de cerrar el servidor
        if self.server and self.last_poll and time.monotonic() - self.last_poll < 5:
            start = self.polls_after_done
            deadline = time.monotonic() + 6
            while time.monotonic() < deadline and self.polls_after_done < start + 2:
                time.sleep(0.2)
        self.stop()
