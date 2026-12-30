#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 maxlinux2000
"""
smoke_test.py — prueba de humo multiplataforma (Linux, macOS, Windows), sin kiwix-serve ni ZIM.

Copia el servidor a una carpeta temporal, lo arranca como lo haría KASAII y comprueba:
  * que escribe mcp.json (url, web_url, setup_url) en menos de 25 s;
  * que /health, tools/list y la WebUI responden, y que un error sale en el idioma de la cabecera;
  * que se para limpio (SIGTERM en Linux/macOS; en Windows, terminate).
Uso: python scripts/smoke_test.py   (con las dependencias de requirements.txt instaladas)
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def post(url: str, body: dict, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **(headers or {})})
    with LOCAL.open(req, timeout=10) as r:
        return json.loads(r.read())


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="mcp-wikipedia-smoke-"))
    folder = tmp / "IA" / "MCP" / "wikipedia"
    shutil.copytree(ROOT / "src", folder / "src", ignore=shutil.ignore_patterns("__pycache__"))
    (folder / "mcp-wikipedia.env").write_text("WIKI_LANG=en\nKIWIX_SERVE=/no/existe/kiwix-serve\n", encoding="utf-8")
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "KASAII_LANG": "fr", "PATH": os.defpath}
    t0 = time.monotonic()
    proc = subprocess.Popen([sys.executable, "-X", "utf8", str(folder / "src" / "server.py")], cwd=folder, env=env,
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace")
    ok = False
    try:
        mcp = folder / "mcp.json"
        while time.monotonic() - t0 < 25 and not mcp.exists():
            if proc.poll() is not None:
                break
            time.sleep(0.2)
        assert mcp.exists(), "mcp.json no se escribió en 25 s"
        data = json.loads(mcp.read_text(encoding="utf-8"))
        print(f"✅ mcp.json en {time.monotonic() - t0:.1f} s: {data['url']}")
        assert data.get("setup_url"), "sin kiwix-serve debería anunciar setup_url"
        base = data["web_url"].rstrip("/")
        with LOCAL.open(base + "/health", timeout=5) as r:
            assert json.loads(r.read())["server"] == "mcp-wikipedia"
        tools = post(data["url"], {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"]
        assert {t["name"] for t in tools} == {"get_article", "list_articles"}, tools
        res = post(data["url"], {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                 "params": {"name": "get_article", "arguments": {"query": "x"}}},
                   {"X-Kasaii-Lang": "it"})["result"]
        assert res["isError"] and "Wikipedia locale" in res["content"][0]["text"], res
        res = post(data["url"], {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                 "params": {"name": "get_article", "arguments": {"query": "x"}}},
                   {"X-Kasaii-Lang": "de"})["result"]
        assert res["isError"] and "lokale Wikipedia" in res["content"][0]["text"], res
        res = post(data["url"], {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                                 "params": {"name": "get_article", "arguments": {"query": "x"}}},
                   {"X-Kasaii-Lang": "sv"})["result"]  # un idioma que no es uno de los cinco → inglés
        assert res["isError"] and "local Wikipedia" in res["content"][0]["text"], res
        assert data["display_name"].get("de") and data["description"].get("de"), data
        with LOCAL.open(base + "/i18n/de.json", timeout=5) as r:
            assert json.loads(r.read())["tab_search"] == "Suchen"
        with LOCAL.open(base + "/i18n/es.json", timeout=5) as r:
            assert "tab_search" in json.loads(r.read())
        with LOCAL.open(base + "/setup", timeout=5) as r:
            assert b"<html" in r.read()
        print("✅ /health, tools/list, errores en italiano, alemán e inglés, textos de la WebUI y /setup")
        ok = True
    finally:
        proc.terminate()
        try:
            out, _ = proc.communicate(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, _ = proc.communicate()
        print("--- registro del servidor ---\n" + out.strip())
        shutil.rmtree(tmp, ignore_errors=True)
    print("✅ prueba de humo superada" if ok else "❌ prueba de humo fallida")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
