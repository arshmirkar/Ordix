"""
ORDIX Thin HTTP Router, Static Asset Server & PyWebView Launcher (v1.3)
"""

from __future__ import annotations

import faulthandler
import http.server
import importlib
import json
import os
import sys
import threading
import time
import traceback
import urllib.parse
import webview

from . import hf_downloader as HF
from . import logic_engine as le
from . import model_manager as MM
from . import paths as P
from .chat_store import ChatStore
from .mcp_client import MCPManager
from .run_manager import RunManager

CHAT_STORE = ChatStore(P.CHATS_DIR, keep_active=15, max_days=7)

MCP_MANAGER = MCPManager(
    load_settings=P.load_settings,
    default_workspace=P.OUTPUTS_DIR,
    local_opener=MM.LOCAL_OPENER,
)

RUN_MANAGER = RunManager(
    load_state=P.load_state,
    load_settings=P.load_settings,
    chat_store=CHAT_STORE,
    model_telemetry=MM.MODEL_TELEMETRY,
    local_opener=MM.LOCAL_OPENER,
    central_brain_name=P.CENTRAL_BRAIN_NAME,
    ensure_central_brain=P.ensure_central_brain,
    get_brain_prompt=P.get_brain_prompt,
    append_learned_knowledge=P.append_learned_knowledge,
    node_context_limit=P.node_context_limit,
    is_usb_model_running=MM.is_usb_model_running,
    same_underlying_model=MM.same_underlying_model,
    unload_other_live_models=MM.unload_other_live_models,
    load_model_into_vram=MM.load_model_into_vram,
    unload_model_from_vram=MM.unload_model_from_vram,
    resolve_logic_nodes=P.resolve_logic_nodes,
    save_cursor_updates=P.save_cursor_updates,
    mcp_manager=MCP_MANAGER,
)

PAGE_ROUTES = {
    "/": ("home.html", "home", "HOME_HTML"),
    "/config": ("config.html", "config", "CONFIG_HTML"),
    "/chat": ("chat.html", "chat", "CHAT_HTML"),
    "/brains": ("brains.html", "brains", "BRAINS_HTML"),
    "/settings": ("settings.html", "settings", "SETTINGS_HTML"),
    "/md_editor": ("md_editor.html", "md_editor", "MD_EDITOR_HTML"),
}

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}


def _load_page_html(route: str) -> str:
    fname, mod_name, attr_name = PAGE_ROUTES.get(route, PAGE_ROUTES["/"])
    static_path = os.path.join(P.STATIC_DIR, fname)
    if os.path.isfile(static_path):
        with open(static_path, "r", encoding="utf-8") as f:
            return f.read()
    mod = importlib.import_module(f".{mod_name}", package=__package__)
    return getattr(mod, attr_name)


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        if path.startswith("/static/"):
            self._serve_static(path[len("/static/"):])
            return

        if path in PAGE_ROUTES:
            self._send_html(_load_page_html(path))
        elif path == "/api/brains":
            self._send_json({"brains": P.list_brains()})
        elif path == "/api/settings":
            self._send_json({"settings": P.load_settings(), "telemetry": MM.MODEL_TELEMETRY})
        elif path == "/api/chats":
            self._send_json({"chats": CHAT_STORE.list_chats()})
        elif path.startswith("/api/chats/"):
            cid = urllib.parse.unquote(path.split("/api/chats/", 1)[1])
            self._send_json({"chat": CHAT_STORE.load_chat(cid)})
        elif path == "/api/scan":
            self._send_json({"state": P.load_state(), "gpu": MM.CACHED_GPU})
        elif path == "/api/layouts":
            self._send_json({"layouts": P.list_layouts()})
        elif path == "/api/mcp/servers":
            refresh = (qs.get("refresh") or ["0"])[0] == "1"
            self._send_json({"ok": True, **MCP_MANAGER.list_catalog(refresh=refresh)})
        elif path == "/api/models/available":
            refresh = (qs.get("refresh") or ["0"])[0] == "1"
            self._send_json({"ok": True, "models": MM.list_available_models(refresh=refresh)})
        elif path == "/api/models/search":
            q = (qs.get("q") or [""])[0]
            try:
                self._send_json({"ok": True, "models": HF.search_hf_gguf(q), "free_gb": HF.usb_free_gb()})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)[:120], "models": [], "free_gb": HF.usb_free_gb()})
        elif path == "/api/models/files":
            repo = (qs.get("repo") or [""])[0]
            try:
                self._send_json({"ok": True, "files": HF.list_hf_gguf_files(repo), "free_gb": HF.usb_free_gb()})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)[:120], "files": []})
        elif path == "/api/models/downloads":
            self._send_json({"jobs": HF.list_downloads(), "free_gb": HF.usb_free_gb()})
        elif path == "/api/logic/catalog":
            self._send_json({"ok": True, "nodes": le.load_plugin_nodes()})
        elif path == "/api/logic/state":
            self._handle_logic_state(qs)
        elif path == "/api/runs/state":
            self._send_json({"ok": True, "run": RUN_MANAGER.get_snapshot()})
        elif path == "/api/runs/stream":
            RUN_MANAGER.stream_sse(self)
        elif path.startswith("/api/"):
            self._send_json({"ok": False, "error": "Unknown endpoint"}, status=404)
        else:
            self._send_html(_load_page_html("/"))

    def do_POST(self):
        path = urllib.parse.urlsplit(self.path).path
        try:
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            body = json.loads(raw) if raw.strip() else {}
            if not isinstance(body, dict):
                raise ValueError("JSON body must be an object")
        except Exception as e:
            self._send_json({"ok": False, "error": f"Invalid JSON: {e}"}, status=400)
            return

        if path == "/api/state":
            merged = P.merge_client_state(body)
            P.save_state(merged)
            self._send_json({"ok": True, "state": merged})

        elif path == "/api/settings":
            old_cfg = P.load_settings()
            new_cfg = P.save_settings(body)
            MM.reload_active_if_ctx_changed(old_cfg, new_cfg)
            self._send_json({"ok": True, "settings": new_cfg})

        elif path == "/api/chats":
            action = body.get("action", "save")
            if action == "save":
                saved = CHAT_STORE.save_chat(body.get("chat", {}))
                self._send_json({"ok": True, "chat": saved, "chats": CHAT_STORE.list_chats()})
            elif action == "delete":
                CHAT_STORE.delete_chat(body.get("id", ""))
                self._send_json({"ok": True, "chats": CHAT_STORE.list_chats()})
            elif action == "clear":
                CHAT_STORE.clear_chats(include_archives=bool(body.get("include_archives", False)))
                self._send_json({"ok": True, "chats": CHAT_STORE.list_chats()})
            else:
                self._send_json({"ok": False, "error": "Unknown chat action"}, status=400)

        elif path == "/api/download":
            out_dir = P.resolve_download_dir(body.get("target", "downloads"))
            os.makedirs(out_dir, exist_ok=True)
            safe_name = os.path.basename(body.get("filename") or "ordix_code.txt")
            fpath = os.path.join(out_dir, safe_name)
            P.write_text_atomic(fpath, body.get("content") or "")
            self._send_json({"ok": True, "path": fpath})

        elif path == "/api/demo":
            P.save_state(P.default_demo_state())
            self._send_json({"ok": True})

        elif path == "/api/brains":
            self._handle_brains_post(body)

        elif path == "/api/mcp/servers":
            self._handle_mcp_post(body)

        elif path == "/api/node/switch_model":
            nid = body.get("node_id", "")
            target_uid = body.get("target_uid", "")
            avail = MM.list_available_models(refresh=False)
            target = next((m for m in avail if m["uid"] == target_uid), None)
            if not target:
                avail = MM.list_available_models(refresh=True)
                target = next((m for m in avail if m["uid"] == target_uid), None)
            if not target:
                self._send_json({"ok": False, "error": "Selected model not found on device"}, status=404)
            else:
                ok, st, err = P.switch_node_model(nid, target)
                self._send_json({"ok": ok, "state": st, "error": err})

        elif path == "/api/model/toggle":
            err, st = MM.toggle_model_async(body.get("node", {}))
            self._send_json({"ok": True, "error": err, "state": st})

        elif path == "/api/model/force_unload":
            if body.get("all"):
                st = MM.force_unload_all_vram()
            else:
                MM.unload_model_from_vram(body.get("node", {}))
                st = MM.probe_live_models()
            self._send_json({"ok": True, "state": st})

        elif path == "/api/layouts":
            action = body.get("action")
            name = (body.get("name") or "").strip()
            if action == "save":
                saved = P.save_layout(name)
                self._send_json({"ok": True, "saved": saved, "layouts": P.list_layouts()})
            elif action == "load":
                ok, st, missing = P.apply_layout(name, MM.probe_live_models)
                self._send_json({"ok": ok, "state": st, "missing": missing, "layouts": P.list_layouts()})
            elif action == "delete":
                fpath = os.path.join(P.LAYOUTS_DIR, f"{P.safe_layout_name(name)}.json")
                if os.path.exists(fpath):
                    os.remove(fpath)
                self._send_json({"ok": True, "layouts": P.list_layouts()})
            else:
                self._send_json({"ok": False, "error": "Unknown layout action"}, status=400)

        elif path == "/api/models/download":
            try:
                job = HF.start_model_download(
                    body.get("url", ""),
                    body.get("filename", ""),
                    on_complete=MM.probe_live_models,
                )
                self._send_json({"ok": True, "job": job})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, status=400)

        elif path == "/api/models/download_cancel":
            HF.cancel_download(body.get("id", ""))
            self._send_json({"ok": True})

        elif path == "/api/logic/spawn":
            st = P.load_state()
            clone_id = body.get("clone_from_id")
            src = next((n for n in st["nodes"] if n["id"] == clone_id), None) if clone_id else None
            x = int(body.get("x") or ((src["x"] + 255) if src else 180))
            y = int(body.get("y") or ((src["y"] + 24) if src else 140))
            node = le.create_logic_node(body.get("logic_type", "log"), x=x, y=y, clone_from=src)
            st["nodes"].append(node)
            P.save_state(st)
            self._send_json({"ok": True, "node": node, "state": st})

        elif path == "/api/logic/update":
            self._handle_logic_update(body)

        elif path == "/api/logic/plan":
            st = P.load_state()
            if body.get("reset", True):
                le.prepare_run_stores(st)
            self._send_json({"ok": True, "plan": le.build_execution_plan(st)})

        elif path == "/api/runs/start":
            self._send_json({"ok": True, "run": RUN_MANAGER.start(body)})

        elif path == "/api/runs/stop":
            RUN_MANAGER.stop()
            self._send_json({"ok": True})

        elif path == "/api/runs/approve":
            ok = RUN_MANAGER.resolve_approval(body.get("approval_id", ""), body.get("action", "deny"))
            self._send_json({"ok": ok})

        else:
            self._send_json({"ok": False, "error": "Unknown endpoint"}, status=404)

    def _handle_mcp_post(self, body: dict):
        action = body.get("action", "save")
        cfg = P.load_settings()
        servers = list(cfg.get("mcp_servers") or [])

        if action == "save":
            srv = dict(body.get("server") or {})
            sid = (srv.get("id") or "").strip()
            if not sid:
                base = "".join(
                    ch if ch.isalnum() or ch in "_-" else "_"
                    for ch in (srv.get("nickname") or "mcp")
                ).strip("_").lower() or "mcp"
                sid = f"{base}_{int(time.time()) % 10000}"
                srv["id"] = sid
            srv.setdefault("enabled", True)
            srv.setdefault("tool_nicknames", {})
            srv.setdefault("tool_policies", {})
            idx = next((i for i, s in enumerate(servers) if s.get("id") == sid), -1)
            if idx >= 0:
                servers[idx] = {**servers[idx], **srv}
            else:
                servers.append(srv)
            cfg["mcp_servers"] = servers
            P.save_settings(cfg)
            MCP_MANAGER.refresh_server(sid)
            self._send_json({"ok": True, **MCP_MANAGER.list_catalog(refresh=False)})

        elif action == "delete":
            sid = body.get("id", "")
            cfg["mcp_servers"] = [s for s in servers if s.get("id") != sid]
            P.save_settings(cfg)
            st = P.load_state()
            prefix = f"{sid}::"
            changed = False
            for n in st.get("nodes", []):
                tools = n.get("mcp_tools") or []
                filtered = [t for t in tools if not t.startswith(prefix)]
                if len(filtered) != len(tools):
                    n["mcp_tools"] = filtered
                    changed = True
            if changed:
                P.save_state(st)
            self._send_json({"ok": True, **MCP_MANAGER.list_catalog(refresh=False)})

        elif action == "refresh":
            sid = body.get("id", "")
            res = MCP_MANAGER.refresh_server(sid) if sid else {"ok": True}
            self._send_json({
                "ok": bool(res.get("ok", True)),
                "error": res.get("error", ""),
                **MCP_MANAGER.list_catalog(refresh=False),
            })

        elif action == "tool_meta":
            sid = body.get("server_id", "")
            tname = body.get("tool_name", "")
            for s in servers:
                if s.get("id") == sid:
                    if "nickname" in body:
                        s.setdefault("tool_nicknames", {})[tname] = str(body["nickname"]).strip() or tname
                    if "policy" in body and body["policy"] in ("auto", "ask", "disabled"):
                        s.setdefault("tool_policies", {})[tname] = body["policy"]
                    break
            cfg["mcp_servers"] = servers
            P.save_settings(cfg)
            self._send_json({"ok": True, **MCP_MANAGER.list_catalog(refresh=False)})

        else:
            self._send_json({"ok": False, "error": "Unknown MCP action"}, status=400)

    def _handle_brains_post(self, body: dict):
        action = body.get("action")
        if action == "save":
            old_name = (body.get("old_name") or "").strip()
            new_name = (body.get("name") or "").strip()
            content = body.get("content", "")
            if old_name and old_name.upper() == P.CENTRAL_BRAIN_NAME:
                new_name = P.CENTRAL_BRAIN_NAME
            elif new_name.upper() == P.CENTRAL_BRAIN_NAME and (not old_name or old_name.upper() != P.CENTRAL_BRAIN_NAME):
                new_name = "ORDIX_Custom"

            new_fname = P.safe_brain_filename(new_name)
            new_clean = new_fname[:-3]
            new_path = os.path.join(P.BRAINS_DIR, new_fname)

            if old_name and old_name.lower() != new_clean.lower() and os.path.exists(new_path):
                self._send_json({"ok": False, "error": f"Brain '{new_clean}' already exists"}, status=409)
                return

            if old_name and old_name != new_clean and old_name.upper() != P.CENTRAL_BRAIN_NAME:
                old_path = os.path.join(P.BRAINS_DIR, P.safe_brain_filename(old_name))
                if os.path.exists(old_path):
                    os.remove(old_path)
                P.sync_brain_bindings(old_name, new_clean)

            P.write_text_atomic(new_path, content)
        elif action == "delete":
            target_name = (body.get("name") or "").strip()
            if target_name.upper() != P.CENTRAL_BRAIN_NAME:
                target = os.path.join(P.BRAINS_DIR, P.safe_brain_filename(target_name))
                if os.path.exists(target):
                    os.remove(target)
                P.sync_brain_bindings(target_name, "")
        elif action == "open":
            P.open_local_brain_file(body.get("name", P.CENTRAL_BRAIN_NAME))
        self._send_json({"ok": True, "brains": P.list_brains()})

    def _handle_logic_state(self, qs: dict):
        ltype = (qs.get("type") or ["log"])[0]
        sid = (qs.get("store_id") or [""])[0]
        nid = (qs.get("node_id") or [""])[0]
        st = P.load_state()
        node = next((n for n in st.get("nodes", []) if n["id"] == nid), None)
        cfg = (node or {}).get("config") or {}
        if ltype == "log":
            store = le.LogStore(sid)
            meta = store.load_meta()
            win = store.render_window(cfg.get("window"))
            md_text = store.md_path.read_text(encoding="utf-8") if store.md_path.exists() else ""
            self._send_json({"ok": True, "type": "log", "store_id": sid, "commits": meta.get("commits", []), "window": win, "md_text": md_text, "config": cfg})
        elif ltype == "ledger":
            store = le.LedgerStore(sid)
            data = store.load()
            md_text = store.md_path.read_text(encoding="utf-8") if store.md_path.exists() else ""
            self._send_json({"ok": True, "type": "ledger", "store_id": sid, "items": data.get("items", []), "md_text": md_text, "config": cfg})
        else:
            self._send_json({"ok": False, "error": "Unknown logic type"}, status=400)

    def _handle_logic_update(self, body: dict):
        st = P.load_state()
        nid = body.get("node_id", "")
        action = body.get("action", "config")
        node = next((n for n in st["nodes"] if n["id"] == nid), None)
        if not node or node.get("kind") != "logic":
            self._send_json({"ok": False, "error": "Logic node not found"}, status=404)
            return
        cfg = node.setdefault("config", {})
        ltype = node.get("logic_type")
        sid = cfg.get("store_id", "")

        if action == "config":
            for k in ("prompt", "persistent", "overwrite", "require_all_ticked", "routes"):
                if k in body:
                    cfg[k] = body[k]
            if "window" in body and isinstance(body["window"], dict):
                cfg.setdefault("window", {}).update(body["window"])
            if "nickname" in body:
                node["nickname"] = str(body["nickname"]).strip()
            if "persistent" in body:
                for other in st["nodes"]:
                    if other.get("kind") == "logic" and (other.get("config") or {}).get("store_id") == sid:
                        other["config"]["persistent"] = body["persistent"]
            P.save_state(st)
        elif action == "clear":
            (le.LogStore(sid) if ltype == "log" else le.LedgerStore(sid)).clear()
        elif action == "toggle_item" and ltype == "ledger":
            le.LedgerStore(sid).toggle_item(body.get("item_id", ""), bool(body.get("checked")), actor="user")
        elif action == "add_item" and ltype == "ledger":
            text = (body.get("text") or "").strip()
            if text:
                le.LedgerStore(sid).add_items("user", [text])
        elif action == "delete_item" and ltype == "ledger":
            store = le.LedgerStore(sid)
            data = store.load()
            data["items"] = [i for i in data.get("items", []) if i["id"] != body.get("item_id")]
            store.save(data)
        self._send_json({"ok": True, "node": node, "state": st})

    def _serve_static(self, rel_path: str):
        clean = os.path.normpath(urllib.parse.unquote(rel_path)).lstrip("\\/")
        full = os.path.abspath(os.path.join(P.STATIC_DIR, clean))
        if os.path.commonpath([os.path.abspath(P.STATIC_DIR), full]) != os.path.abspath(P.STATIC_DIR):
            self.send_error(403)
            return
        if not os.path.isfile(full):
            self.send_error(404)
            return
        ext = os.path.splitext(full)[1].lower()
        ctype = MIME_TYPES.get(ext, "application/octet-stream")
        try:
            with open(full, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except OSError:
            pass

    def _send_html(self, html: str, status: int = 200):
        data = html.encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except OSError:
            pass

    def _send_json(self, obj: dict, status: int = 200):
        data = json.dumps(obj).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except OSError:
            pass

    def log_message(self, *_):
        pass


def start_ui():
    try:
        _crash_f = open(P.CRASH_LOG_FILE, "a", encoding="utf-8")
        faulthandler.enable(_crash_f)

        def _log_exc(exc_type, exc_val, exc_tb):
            with open(P.CRASH_LOG_FILE, "a", encoding="utf-8") as cf:
                cf.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} ---\n")
                traceback.print_exception(exc_type, exc_val, exc_tb, file=cf)

        sys.excepthook = _log_exc
        threading.excepthook = lambda args: _log_exc(args.exc_type, args.exc_value, args.exc_traceback)
    except Exception:
        pass
    
    P.ensure_central_brain()
    CHAT_STORE.archive_old_chats()
    P.load_settings()
    P.load_state()
    MM.start_background_scanner()

    MM._kill_port_owner(P.PORT)

    class _OrdixHTTPServer(http.server.ThreadingHTTPServer):
        allow_reuse_address = False
        daemon_threads = True
        
        def handle_error(self, request, client_address):
            exc = sys.exc_info()[1]
            if isinstance(exc, (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)):
                return
            super().handle_error(request, client_address)

    server = _OrdixHTTPServer(("127.0.0.1", P.PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    webview.create_window(
        title="ORDIX",
        url=f"http://127.0.0.1:{P.PORT}/",
        width=1280,
        height=800,
        min_size=(860, 560),
        resizable=True,
        background_color="#121316",
    )
    webview.start()
    MCP_MANAGER.close_all()
    MM.stop_managed_llama(clear_orphans=True)
    server.shutdown()
    server.server_close()

