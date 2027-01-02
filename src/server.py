#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
"""
mcp-wikipedia — servidor MCP (streamable-http) + WebUI para la Wikipedia local (Kiwix).

Contrato KASAII:
  * corre en primer plano; kiwix-serve es un proceso hijo y muere con él;
  * abre su puerto (> 10000, el de la vez anterior si está libre) y DESPUÉS escribe mcp.json
    con `url` (MCP) y `web_url` (WebUI) reales;
  * termina limpio con SIGTERM; tolera taskkill /T /F (restos se limpian al arrancar);
  * registro por stdout/stderr; configuración en mcp-wikipedia.env de su carpeta.

Rutas:
  POST /mcp           JSON-RPC MCP (initialize, tools/list, tools/call, ping)
  GET  /              WebUI (acepta ?embed=kasaii&theme=dark|light)
  GET  /health        estado
  /api/...            API de la WebUI (solo desde la propia página)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


def _ensure_stdio() -> None:
    """Con pythonw.exe (modo --service en Windows) no hay stdout: se registra en un fichero."""
    if sys.stdout is None or sys.stderr is None:
        logdir = Path(__file__).resolve().parent.parent / "logs"
        logdir.mkdir(exist_ok=True)
        f = open(logdir / "server.log", "a", encoding="utf-8", buffering=1)
        sys.stdout = sys.stdout or f
        sys.stderr = sys.stderr or f
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(line_buffering=True, errors="replace")
        except Exception:
            pass


_ensure_stdio()
sys.path.insert(0, str(Path(__file__).resolve().parent))

import argparse  # noqa: E402
import asyncio  # noqa: E402
import contextvars  # noqa: E402
import hmac  # noqa: E402
import json  # noqa: E402
import signal  # noqa: E402
import threading  # noqa: E402
import re  # noqa: E402
import urllib.parse  # noqa: E402

import i18n  # noqa: E402
import runtime as rt  # noqa: E402
from i18n import LocalizedError, t  # noqa: E402
from runtime import log  # noqa: E402

i18n.set_lang(None)  # KASAII_LANG, si no el idioma del sistema, si no inglés
# Idioma de la petición en curso (cabeceras X-Kasaii-Lang / Accept-Language); asyncio.to_thread lo hereda.
REQ_LANG = contextvars.ContextVar("req_lang", default=None)


def lang_of(request) -> str:
    """Idioma de una petición: X-Kasaii-Lang, Accept-Language o el de arranque."""
    explicit = request.headers.get("x-kasaii-lang")
    if explicit:  # un idioma que no es uno de los cinco se trata como inglés
        return i18n.norm(explicit) or "en"
    return i18n.from_accept_language(request.headers.get("accept-language")) or i18n.current()


def tr(key: str, **kw) -> str:
    return t(key, REQ_LANG.get(), **kw)


def show(err) -> str:
    return i18n.render(err, REQ_LANG.get())

try:
    import uvicorn
    from fastapi import FastAPI, HTTPException, Request, Response
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import FileResponse, JSONResponse
    import kiwix_tools
    import wiki
    import zim_download
except ImportError as e:  # pragma: no cover
    log(t("log_missing_dep", err=e))
    raise SystemExit(1)

WEBUI = Path(__file__).resolve().parent / "webui" / "index.html"
ICON = Path(__file__).resolve().parent / "webui" / "icon.svg"
SUPPORTED_VERSIONS = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
LOCAL_ORIGIN_RE = re.compile(r"^https?://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?$", re.I)


# =========================================================================== estado
class AppState:
    def __init__(self, settings: rt.Settings):
        self.settings = settings
        self.port = None
        self.kiwix = None
        self.kiwix_error = None  # LocalizedError: se traduce al idioma de quien lo lea
        self.zim = None
        self.kiwix_lock = threading.RLock()
        self.dl = {"status": "idle", "file": "", "done": 0, "total": 0, "error": "", "activate": False}
        self.dl_cancel = threading.Event()
        self.dl_thread = None
        self.dl_error = None
        self.kx = {"status": "idle", "done": 0, "total": 0}
        self.kx_thread = None
        self.kx_error = None

    # -- kiwix
    def start_kiwix(self, preferred_port=None) -> None:
        with self.kiwix_lock:
            s = self.settings
            binary = rt.find_kiwix(s)
            zim = rt.pick_zim(s)
            self.zim = zim
            if not binary:
                self.kiwix_error = LocalizedError("kiwix_not_found")
            elif not zim:
                self.kiwix_error = LocalizedError("no_zim", dir=s.zim_dir)
            else:
                self.kiwix_error = None
            if self.kiwix_error:
                log("⚠️  " + self.kiwix_error.render())
                if self.kiwix:
                    self.kiwix.stop()
                return
            if self.kiwix is None or self.kiwix.binary != binary:
                if self.kiwix:
                    self.kiwix.stop()
                self.kiwix = rt.KiwixProcess(binary)
            pinned = s.pinned_kiwix_port
            exclude = {self.port} if self.port else set()
            tries = [pinned] if pinned else [None, None]
            last = None
            for i, _ in enumerate(tries):
                if pinned:
                    port = pinned
                else:
                    pref = preferred_port if i == 0 else None
                    port = rt.pick_free_port(pref or rt.DEFAULT_KIWIX_PORT, exclude)
                try:
                    self.kiwix.start(zim, port)
                    log(t("log_kiwix_ready", url=self.kiwix.url, file=zim.name))
                    return
                except Exception as e:
                    last = e
                    exclude.add(port)
                    log(t("log_kiwix_port_failed", port=port, err=i18n.render(e)))
                    # un segundo intento solo si se cerró enseguida (puerto ocupado…), no si no respondió:
                    # así el servidor se anuncia siempre antes de los 25 s que espera KASAII
                    if not (isinstance(e, LocalizedError) and e.key == "kiwix_exited"):
                        break
            self.kiwix_error = LocalizedError("kiwix_failed", err=last)

    def restart_kiwix(self) -> None:
        with self.kiwix_lock:
            prev = self.kiwix.port if self.kiwix else None
            if self.kiwix:
                self.kiwix.stop()
            self.settings = rt.Settings.load()
            self.start_kiwix(prev)
            if self.port:
                rt.write_mcp_json(self.port, self.kiwix.port if self.kiwix_ready() else prev, self.settings.token,
                                  setup=self.needs_setup())

    def needs_setup(self) -> bool:
        """Falta la configuración inicial: no hay kiwix-serve o no hay ningún ZIM."""
        return not rt.find_kiwix(self.settings) or not rt.list_zims(self.settings.zim_dir)

    def install_kiwix(self) -> None:
        """Descarga kiwix-tools a bin/ en segundo plano (desde la configuración inicial)."""
        if self.kx_thread and self.kx_thread.is_alive():
            raise LocalizedError("api_kiwix_busy")
        self.kx = {"status": "downloading", "done": 0, "total": 0}
        self.kx_error = None

        def progress(done, total):
            self.kx["done"], self.kx["total"] = done, total

        for key in ("KIWIX_TOOLS_VERSION", "KIWIX_TOOLS_MIRROR"):  # del .env al entorno de kiwix_tools
            if self.settings.get(key):
                os.environ[key] = self.settings.get(key)

        def run():
            try:
                exe = kiwix_tools.install(rt.ROOT / "bin", progress, log=log)
                rt.update_env_file(rt.ENV_FILE, {"KIWIX_SERVE": ""})  # el de bin/ tiene prioridad
                log(t("log_kiwix_installed", path=exe))
                self.kx["status"] = "done"
                self.restart_kiwix()
            except Exception as e:
                self.kx_error = e
                self.kx["status"] = "error"
                log("❌ " + i18n.render(e))

        self.kx_thread = threading.Thread(target=run, name="kiwix-install", daemon=True)
        self.kx_thread.start()

    def kiwix_ready(self) -> bool:
        return bool(self.kiwix and self.kiwix.running() and not self.kiwix_error)

    def client(self) -> "wiki.Kiwix":
        if not self.kiwix_ready():
            err = self.kiwix_error or LocalizedError("kiwix_not_running")
            raise wiki.KiwixError(err.key, **err.params)
        return wiki.Kiwix(self.kiwix.url, book=self.zim.stem if self.zim else None,
                          timeout=min(self.settings.timeout, 30))

    def clamp_words(self, value) -> int:
        try:
            n = int(value)
        except (TypeError, ValueError):
            n = self.settings.default_max_words
        return max(50, min(n, self.settings.max_words_limit))

    # -- descargas
    def start_download(self, item: dict, activate: bool) -> None:
        if self.dl_thread and self.dl_thread.is_alive():
            raise LocalizedError("dl_running")
        self.dl_cancel.clear()
        self.dl_error = None
        self.dl = {"status": "downloading", "file": item["file"], "done": 0, "total": item.get("size", 0),
                   "error": "", "activate": activate}
        dest = self.settings.zim_dir / item["file"]

        def progress(done, total):
            self.dl["done"], self.dl["total"] = done, total

        def run():
            try:
                zim_download.download(item["url"], dest, progress, self.dl_cancel)
                self.dl["status"] = "done"
                log(t("log_downloaded", file=dest.name))
                if activate or not self.kiwix_ready():
                    rt.update_env_file(rt.ENV_FILE, {"WIKI_ZIM": dest.name})
                    self.restart_kiwix()
            except InterruptedError:
                self.dl["status"] = "cancelled"
            except Exception as e:
                self.dl_error = e
                self.dl.update(status="error", error=i18n.render(e))
                log(t("log_download_failed", file=item["file"], err=i18n.render(e)))

        self.dl_thread = threading.Thread(target=run, name="zim-download", daemon=True)
        self.dl_thread.start()

    def shutdown(self) -> None:
        self.dl_cancel.set()
        if self.kiwix:
            self.kiwix.stop()


STATE: AppState = None  # se crea en main()


# =========================================================================== herramientas MCP
LANG_NAMES = {"es": "Spanish", "en": "English", "ca": "Catalan", "eu": "Basque", "gl": "Galician", "fr": "French",
              "de": "German", "it": "Italian", "pt": "Portuguese", "nl": "Dutch", "pl": "Polish", "ru": "Russian"}


def _zim_facts() -> tuple:
    """(idioma, ejemplo de path, frase sobre el contenido) según el ZIM en uso."""
    info = rt.zim_info(STATE.zim) if STATE.zim else {}
    lang = info.get("lang") or STATE.settings.lang
    lang_txt = f"{LANG_NAMES.get(lang, lang)} ({lang})"
    book = STATE.zim.stem if STATE.zim else "wikipedia_xx_all_nopic_2026-01"
    example = {"es": "Julio César", "ca": "Juli Cèsar", "fr": "Jules César", "de": "Gaius Iulius Caesar",
               "it": "Gaio Giulio Cesare", "pt": "Júlio César"}.get(lang, "Julius Caesar")
    ex_path = f"/content/{book}/{example.replace(' ', '_')}"
    scope = ("Note: this copy is the small \"mini\" edition. Each article has only its introduction, "
             "not the full text." if info.get("flavour") == "mini" else "")
    return lang_txt, example, ex_path, scope


def tools_spec() -> list:
    """Descripciones para el modelo, en inglés (los modelos locales pequeños las siguen mejor):
    frases cortas, primero qué hace y cuándo usarla, reglas numeradas y un ejemplo por parámetro."""
    s = STATE.settings
    lang_txt, example, ex_path, scope = _zim_facts()
    return [
        {
            "name": "get_article",
            "description": (
                "Get the text of one Wikipedia article from the offline copy on this computer. "
                "Use this tool first for any factual question: people, places, history, science, dates, definitions.\n"
                "Rules:\n"
                f"1. Write the query in {lang_txt}, the language of this Wikipedia. "
                f"Use the article title if you know it, for example \"{example}\".\n"
                "2. Answer only with facts from the returned text, and say which article you used. "
                "Do not add facts that are not in the text.\n"
                "3. If the result is a list of possible articles (a disambiguation page), choose the right one "
                "and call get_article again with its path.\n"
                "4. If the text ends with \"[truncated]\" and you need more, call get_article again with the same "
                f"path and a bigger max_words (maximum {s.max_words_limit}).\n"
                + (scope.strip() if scope else "")
            ).strip(),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string",
                              "description": (f"Article title or topic, in {lang_txt}. Example: \"{example}\". "
                                              "Needed unless you give path.")},
                    "path": {"type": "string",
                             "description": ("Optional. Exact article path copied from a previous result. "
                                             f"Example: \"{ex_path}\".")},
                    "max_words": {"type": "integer", "default": s.default_max_words, "minimum": 50,
                                  "maximum": s.max_words_limit,
                                  "description": (f"Optional. How many words to return. Default {s.default_max_words}, "
                                                  f"maximum {s.max_words_limit}.")},
                },
                "required": [],  # query o path: ninguno es obligatorio por sí solo (contrato 2.8.0)
            },
        },
        {
            "name": "list_articles",
            "description": (
                "List Wikipedia articles that match a search, from the offline copy on this computer: "
                "title, path and a short snippet. This tool does NOT return the article text, and the "
                "snippets can be wrong or incomplete.\n"
                "Use it only when get_article returned the wrong article, or when the name is ambiguous "
                "(several people or places with the same name). Then call get_article with the path of the "
                "right article.\n"
                f"Write the query in {lang_txt}. Example: list_articles(query=\"{example}\"), then "
                f"get_article(query=\"{example}\", path=\"<path from the list>\")."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": f"Search words, in {lang_txt}. Example: \"{example}\"."},
                    "limit": {"type": "integer", "default": 8, "minimum": 1, "maximum": 25,
                              "description": "Optional. How many articles to list. Default 8."},
                },
                "required": ["query"],
            },
        },
    ]


def _source_line(art: dict) -> str:
    book = STATE.zim.stem if STATE.zim else "Kiwix"
    return "\n\n---\n" + tr("tool_source", book=book, title=art.get("title") or "?")


def _short(text: str, n: int = 160) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + "…"


def format_article(art: dict) -> str:
    s = STATE.settings
    head = f"Article: “{art.get('title') or '?'}” (path: {art.get('path')})\n\n"
    if art.get("disambiguation"):
        lines = [f"“{art.get('title')}” is a DISAMBIGUATION page: the name can refer to several articles. "
                 "This is not the article itself. Choose the right one and call get_article again with its path:"]
        for o in art.get("options", [])[:30]:
            desc = f" — {_short(o['text'], 120)}" if o.get("text") else ""
            lines.append(f"- {o['title']}{desc}\n  path: {o['path']}")
        if not art.get("options"):
            lines.append(art["markdown"])
        return head + "\n".join(lines) + _source_line(art)
    body = art["markdown"]
    tail = ""
    if art.get("truncated"):
        tail = (f"\n\n(Text truncated at {art.get('words')} words. To read more, call get_article with the same "
                f"path and a larger max_words, up to {s.max_words_limit}.)")
    return head + body + tail + _source_line(art)


TOOL_ALIASES = {"search_wikipedia": "get_article", "wikipedia_list_results": "list_articles"}
TOOL_NAMES = {"get_article", "list_articles"}


async def call_tool(name: str, args: dict):
    name = TOOL_ALIASES.get(name, name)
    query = args.get("query") or args.get("title") or args.get("topic")  # los modelos a veces inventan «title»
    path = args.get("path")
    path = path.strip() if isinstance(path, str) else ""
    if not (isinstance(query, str) and query.strip()) and not (name == "get_article" and path):
        return tr("tool_query_required", example=_zim_facts()[1]), True
    query = (query or "").strip()
    try:
        client = STATE.client()
        if name == "get_article":
            words = STATE.clamp_words(args.get("max_words", STATE.settings.default_max_words))
            art = None
            if path and query and ("__" in path or path.strip("/") in TOOL_NAMES | set(TOOL_ALIASES)):
                path = ""  # los modelos pequeños copian a veces el nombre de la herramienta en path
            if path:
                try:
                    art = await asyncio.to_thread(client.article, path, words)
                except wiki.KiwixError as e:
                    if not query or e.key not in ("kx_http", "kx_bad_path"):
                        raise
                    path = ""  # path inventado o mal copiado: se busca por query
            if not path:
                art = await asyncio.to_thread(client.first, query, words)
            if not art or not art.get("markdown"):
                return tr("tool_no_article", q=query), False
            return format_article(art), False
        if name == "list_articles":
            try:
                limit = max(1, min(int(args.get("limit", 8)), 25))
            except (TypeError, ValueError):
                limit = 8
            res = await asyncio.to_thread(client.search_titled, query, limit)
            if not res:
                return tr("tool_no_matches", q=query), False
            lines = [f"{len(res)} articles match “{query}” (titles only, not the content). "
                     "To read one, call get_article with its path."]
            for i, r in enumerate(res, 1):
                mark = " [disambiguation page]" if r.get("disambiguation") else ""
                lines.append(f"{i}. {r['title']}{mark}\n   path: {r['path']}\n   snippet: {_short(r['snippet'])}")
            return "\n".join(lines), False
    except wiki.KiwixError as e:
        if path and e.key in ("kx_http", "kx_bad_path"):
            return tr("tool_no_path", path=path), True
        return tr("tool_unavailable", err=show(e)), True
    except Exception as e:
        return tr("tool_error", err=show(e)), True
    return tr("tool_unknown", name=name), True


def rpc_result(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def rpc_error(req_id, code, message):
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


async def handle_rpc(msg):
    if not isinstance(msg, dict) or msg.get("jsonrpc") not in (None, "2.0"):
        return rpc_error(None, -32600, "Invalid Request")
    if "method" not in msg:
        return None  # respuesta de un cliente: se ignora
    if "id" not in msg:
        return None  # notificación (p. ej. notifications/initialized)
    method, req_id, params = msg["method"], msg["id"], msg.get("params") or {}
    if method == "initialize":
        requested = params.get("protocolVersion")
        version = requested if requested in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[0]
        return rpc_result(req_id, {
            "protocolVersion": version,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "wikipedia", "title": "Wikipedia (local)", "version": rt.VERSION},
            "instructions": ("Offline Wikipedia. For factual questions: call get_article with the topic; if the "
                             "result is a disambiguation page or the wrong article, use list_articles and then "
                             "get_article with the chosen path. Answer only from the returned text and cite it."),
        })
    if method == "ping":
        return rpc_result(req_id, {})
    if method == "tools/list":
        return rpc_result(req_id, {"tools": tools_spec()})
    if method == "tools/call":
        name = params.get("name")
        if name not in TOOL_NAMES and name not in TOOL_ALIASES:
            return rpc_error(req_id, -32602, f"Unknown tool: {name}")
        text, is_error = await call_tool(name, params.get("arguments") or {})
        return rpc_result(req_id, {"content": [{"type": "text", "text": text}], "isError": is_error})
    if method in ("resources/list", "prompts/list"):
        key = method.split("/")[0]
        return rpc_result(req_id, {key: []})
    return rpc_error(req_id, -32601, f"Method not found: {method}")


# =========================================================================== app
def _host_ok(request: Request) -> bool:
    host = (request.headers.get("host") or "").rsplit(":", 1)[0].strip("[]").lower()
    return host in LOCAL_HOSTS


def ui_guard(request: Request) -> None:
    """La API de la WebUI solo atiende a la propia página (mismo origen, en este equipo).
    Fija además el idioma de la respuesta (la página envía X-Kasaii-Lang con su idioma)."""
    REQ_LANG.set(lang_of(request))
    if not _host_ok(request):
        raise HTTPException(403, tr("api_host"))
    origin = request.headers.get("origin")
    if origin:
        u = urllib.parse.urlparse(origin)
        if (u.hostname or "").lower() not in LOCAL_HOSTS or u.port != STATE.port:
            raise HTTPException(403, tr("api_origin"))
    if request.method != "GET" and request.headers.get("x-wiki-ui") != "1":
        raise HTTPException(403, tr("api_header"))


def build_app() -> FastAPI:
    app = FastAPI(title="mcp-wikipedia", version=rt.VERSION, docs_url=None, redoc_url=None, openapi_url=None)
    extra = STATE.settings.cors_origins
    app.add_middleware(
        CORSMiddleware,
        # páginas de este equipo (p. ej. la WebUI de KASAII) y, si se configuran, otros orígenes
        allow_origin_regex=LOCAL_ORIGIN_RE.pattern,
        allow_origins=extra,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["Mcp-Session-Id"],
    )

    # ---------------- MCP
    async def mcp_post(request: Request):
        token = STATE.settings.token
        authed = bool(token) and hmac.compare_digest(
            request.headers.get("authorization", "").encode(), f"Bearer {token}".encode())
        # Con token correcto no se mira Host: así funcionará cuando KASAII reenvíe las llamadas desde la red de casa
        # (contrato 2.8.0). Sin token, solo nombres de este equipo (protege de webs que apunten aquí su DNS).
        if not authed and not _host_ok(request):
            return JSONResponse(rpc_error(None, -32600, "Host not allowed"), status_code=403)
        # KASAII llama desde su servidor (sin Origin). Una web abierta en el navegador manda su Origin:
        # se rechaza salvo que sea de este equipo o esté en MCP_CORS_ORIGINS ("*" = cualquiera).
        origin = (request.headers.get("origin") or "").rstrip("/")
        if origin and not LOCAL_ORIGIN_RE.match(origin) and "*" not in extra and origin not in extra:
            return JSONResponse(rpc_error(None, -32600, "Origin not allowed"), status_code=403)
        if token:
            if not authed:
                return JSONResponse(rpc_error(None, -32001, "Unauthorized"), status_code=401,
                                    headers={"WWW-Authenticate": "Bearer"})
        REQ_LANG.set(lang_of(request))  # textos para el usuario en el idioma de KASAII
        try:
            body = await request.json()
        except Exception:
            return JSONResponse(rpc_error(None, -32700, "Parse error"), status_code=400)
        if isinstance(body, list):
            out = [r for r in [await handle_rpc(m) for m in body] if r is not None]
            return JSONResponse(out) if out else Response(status_code=202)
        r = await handle_rpc(body)
        return JSONResponse(r) if r is not None else Response(status_code=202)

    app.add_api_route("/mcp", mcp_post, methods=["POST"])

    @app.api_route("/mcp", methods=["GET", "DELETE"])
    async def mcp_no_stream():
        # Sin flujo SSE ni sesiones: el spec permite responder 405.
        return Response(status_code=405, headers={"Allow": "POST"})

    # ---------------- salud y WebUI
    @app.get("/health")
    async def health():
        return {
            "status": "ok", "server": "mcp-wikipedia", "version": rt.VERSION,
            "kiwix": STATE.kiwix_ready(), "zim": STATE.zim.name if STATE.zim else None,
        }

    @app.get("/icon.svg")
    @app.get("/favicon.ico")
    async def icon():
        return FileResponse(ICON, media_type="image/svg+xml", headers={"Cache-Control": "max-age=86400"})

    @app.get("/i18n/{lang}.json")
    async def webui_texts(lang: str):
        # textos de la WebUI (claves web.* de src/i18n/<idioma>.json)
        if lang not in i18n.SUPPORTED:
            raise HTTPException(404)
        data = {k[4:]: v for k, v in i18n.messages(lang).items() if k.startswith("web.")}
        return JSONResponse(data, headers={"Cache-Control": "no-cache"})

    @app.get("/setup")
    async def setup_page():
        # La misma página: con la ruta /setup se abre en modo «configuración inicial»
        return FileResponse(WEBUI, media_type="text/html", headers={"Cache-Control": "no-cache"})

    @app.get("/")
    async def index():
        return FileResponse(WEBUI, media_type="text/html", headers={"Cache-Control": "no-cache"})

    # ---------------- API WebUI
    @app.get("/api/status")
    async def api_status(request: Request):
        ui_guard(request)
        s = STATE.settings
        zims = [rt.zim_info(p) for p in rt.list_zims(s.zim_dir)]
        for z in zims:
            z["active"] = bool(STATE.zim and z["file"] == STATE.zim.name and STATE.kiwix_ready())
        partial = sorted(p.name[:-5] for p in s.zim_dir.glob("*.zim.part")) if s.zim_dir.exists() else []
        return {
            "version": rt.VERSION,
            "mcp_url": f"http://127.0.0.1:{STATE.port}/mcp",
            "web_url": f"http://127.0.0.1:{STATE.port}/",
            "kiwix": {"ready": STATE.kiwix_ready(), "url": STATE.kiwix.url if STATE.kiwix_ready() else "",
                      "error": show(STATE.kiwix_error) if STATE.kiwix_error else "", "binary": STATE.kiwix.binary if STATE.kiwix else rt.find_kiwix(s)},
            "zim": STATE.zim.name if STATE.zim else None,
            "zims": zims, "partial": partial, "zim_dir": str(s.zim_dir),
            "settings": {"lang": s.lang, "default_max_words": s.default_max_words,
                         "max_words_limit": s.max_words_limit},
            "token": bool(s.token), "folder": str(rt.ROOT), "setup": STATE.needs_setup(),
            "download": {**STATE.dl, "error": show(STATE.dl_error) if STATE.dl_error else ""},
            "kiwix_install": {**STATE.kx, "error": show(STATE.kx_error) if STATE.kx_error else ""},
            "lang": REQ_LANG.get(),
        }

    @app.get("/api/search")
    async def api_search(request: Request, q: str = "", limit: int = 12):
        ui_guard(request)
        if not q.strip():
            return {"results": []}
        try:
            res = await asyncio.to_thread(STATE.client().search_titled, q.strip(), limit)
        except wiki.KiwixError as e:
            raise HTTPException(503, show(e))
        return {"results": res}

    @app.get("/api/article")
    async def api_article(request: Request, path: str, max_words: int = 0):
        ui_guard(request)
        words = STATE.clamp_words(max_words or STATE.settings.default_max_words)
        try:
            art = await asyncio.to_thread(STATE.client().article, path, words)
        except wiki.KiwixError as e:
            raise HTTPException(503, show(e))
        art["source"] = _source_line(art).strip(" \n-")
        return art

    @app.get("/api/zim/available")
    async def api_available(request: Request, lang: str = ""):
        ui_guard(request)
        try:
            items = await asyncio.to_thread(zim_download.list_available, lang or STATE.settings.lang,
                                            STATE.settings.mirror)
        except ValueError:
            raise HTTPException(400, tr("api_bad_lang"))
        except Exception as e:
            raise HTTPException(502, tr("api_listing", url=STATE.settings.mirror, err=show(e)))
        local = {p.name for p in rt.list_zims(STATE.settings.zim_dir)}
        for it in items:
            it["installed"] = it["file"] in local
            it["description"] = zim_download.flavour_description(it["flavour"], REQ_LANG.get())
        return {"items": items}

    @app.post("/api/zim/download")
    async def api_download(request: Request):
        ui_guard(request)
        body = await request.json()
        name = str(body.get("file", ""))
        if not zim_download.SAFE_NAME.match(name):
            raise HTTPException(400, tr("api_bad_zim"))
        item = {"file": name, "url": STATE.settings.mirror + name,
                "size": await asyncio.to_thread(zim_download.remote_size, STATE.settings.mirror + name)}
        try:
            STATE.start_download(item, bool(body.get("activate")))
        except LocalizedError as e:
            raise HTTPException(409, show(e))
        return {"ok": True}

    @app.post("/api/zim/cancel")
    async def api_cancel(request: Request):
        ui_guard(request)
        STATE.dl_cancel.set()
        return {"ok": True}

    @app.post("/api/zim/use")
    async def api_use(request: Request):
        ui_guard(request)
        name = str((await request.json()).get("file", ""))
        if not (STATE.settings.zim_dir / name).is_file() or "/" in name or "\\" in name:
            raise HTTPException(404, tr("api_not_in_folder"))
        info = rt.zim_info(Path(name))
        updates = {"WIKI_ZIM": name}
        if info.get("lang"):
            updates["WIKI_LANG"] = info["lang"]
        rt.update_env_file(rt.ENV_FILE, updates)
        await asyncio.to_thread(STATE.restart_kiwix)
        return {"ok": STATE.kiwix_ready(), "error": show(STATE.kiwix_error) if STATE.kiwix_error else ""}

    @app.post("/api/zim/delete")
    async def api_delete(request: Request):
        ui_guard(request)
        name = str((await request.json()).get("file", ""))
        if "/" in name or "\\" in name or not (name.endswith(".zim") or name.endswith(".zim.part")):
            raise HTTPException(400, tr("api_bad_name"))
        p = STATE.settings.zim_dir / name
        if STATE.zim and p.name == STATE.zim.name and STATE.kiwix_ready():
            raise HTTPException(409, tr("api_in_use"))
        if STATE.dl.get("status") == "downloading" and name.startswith(STATE.dl.get("file", "\0")):
            raise HTTPException(409, tr("api_downloading"))
        try:
            p.unlink()
        except FileNotFoundError:
            raise HTTPException(404, tr("api_not_found"))
        if STATE.needs_setup():  # se borró el último ZIM: vuelve la configuración inicial
            rt.write_mcp_json(STATE.port, STATE.kiwix.port if STATE.kiwix_ready() else None,
                              STATE.settings.token, setup=True)
        return {"ok": True}

    @app.post("/api/settings")
    async def api_settings(request: Request):
        ui_guard(request)
        body = await request.json()
        updates = {}
        if "lang" in body:
            lang = str(body["lang"]).strip().lower()
            if not lang or not all(c.isalnum() or c == "-" for c in lang) or len(lang) > 16:
                raise HTTPException(400, tr("api_bad_lang"))
            updates["WIKI_LANG"] = lang
        for key, env in (("default_max_words", "DEFAULT_MAX_WORDS"), ("max_words_limit", "MAX_WORDS_LIMIT")):
            if key in body:
                try:
                    n = int(body[key])
                except (TypeError, ValueError):
                    raise HTTPException(400, tr("api_not_number", key=key))
                if not 50 <= n <= 100000:
                    raise HTTPException(400, tr("api_out_of_range", key=key))
                updates[env] = str(n)
        if not updates:
            return {"ok": True}
        lang_changed = "WIKI_LANG" in updates and updates["WIKI_LANG"] != STATE.settings.lang
        if lang_changed:
            updates["WIKI_ZIM"] = ""  # que elija el más reciente del nuevo idioma
        rt.update_env_file(rt.ENV_FILE, updates)
        STATE.settings = rt.Settings.load()
        if lang_changed:
            await asyncio.to_thread(STATE.restart_kiwix)
        return {"ok": True}

    @app.post("/api/kiwix/install")
    async def api_kiwix_install(request: Request):
        ui_guard(request)
        try:
            STATE.install_kiwix()
        except LocalizedError as e:
            raise HTTPException(409, show(e))
        return {"ok": True}

    @app.post("/api/kiwix/restart")
    async def api_restart(request: Request):
        ui_guard(request)
        await asyncio.to_thread(STATE.restart_kiwix)
        return {"ok": STATE.kiwix_ready(), "error": show(STATE.kiwix_error) if STATE.kiwix_error else ""}

    return app


# =========================================================================== arranque
def main(argv=None) -> int:
    global STATE
    ap = argparse.ArgumentParser(description="mcp-wikipedia (KASAII)")
    ap.add_argument("--port", type=int, help="fija el puerto MCP/WebUI (por defecto, automático)")
    a = ap.parse_args(argv)

    lock = rt.InstanceLock(rt.LOCK_FILE)
    if not lock.acquire():
        url = rt.read_mcp_json().get("url", "?")
        log(t("log_already_running", url=url))
        return 1

    prev = rt.read_mcp_json()
    if rt.is_wikipedia_server(prev.get("port")):
        log(t("log_old_service", port=prev.get("port")))
        lock.release()
        return 1

    def on_term(signum, frame):  # antes de que uvicorn ponga los suyos
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, on_term)
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, on_term)

    settings = rt.Settings.load()
    STATE = AppState(settings)
    rt.kill_stale_kiwix()
    try:
        # 1) auxiliar primero: kiwix-serve debe responder antes de anunciar nada
        STATE.start_kiwix(prev.get("kiwix_port"))
        # 2) abrir el puerto MCP/WebUI
        pinned = a.port or settings.pinned_mcp_port
        exclude = {STATE.kiwix.port} if STATE.kiwix and STATE.kiwix.port else set()
        sock = rt.bind_listen(pinned or prev.get("port") or rt.DEFAULT_MCP_PORT, exclude, pinned=bool(pinned))
        STATE.port = sock.getsockname()[1]
        # 3) y solo entonces escribir mcp.json
        rt.write_mcp_json(STATE.port, STATE.kiwix.port if STATE.kiwix_ready() else None, settings.token,
                          setup=STATE.needs_setup())
        log(t("log_mcp_ready", url=f"http://127.0.0.1:{STATE.port}/mcp"))
        log(t("log_webui", url=f"http://127.0.0.1:{STATE.port}/"))
        if STATE.kiwix_error:
            log(t("log_limited"))
        config = uvicorn.Config(build_app(), log_level="warning", access_log=False,
                                timeout_graceful_shutdown=5, lifespan="off")
        uvicorn.Server(config).run(sockets=[sock])
    except SystemExit:
        pass
    except KeyboardInterrupt:
        pass
    except Exception as e:
        log(f"❌ {i18n.render(e)}")
        return 1
    finally:
        log(t("log_stopping"))
        STATE.shutdown()
        lock.release()
    return 0


if __name__ == "__main__":
    sys.exit(main())
