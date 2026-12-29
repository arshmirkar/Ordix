"""
ORDIX MCP Client & Tool Manager (v1.3 — Pure Stdlib)
Supports:
  - builtin_fs : Zero-dependency sandboxed workspace tools (list_dir, read_file, write_file)
  - stdio      : Local MCP servers (auto-detects 2026-07-28 stateless via server/discover, falls back to 2025-11-25)
  - http       : Streamable HTTP MCP servers (2026-07-28 headers + _meta, auto-fallback to 2025-11-25 sessions)
"""

from __future__ import annotations

import json
import os
import queue
import re
import subprocess
import threading
import time
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
LATEST_PROTOCOL_VERSION = "2026-07-28"
LEGACY_PROTOCOL_VERSION = "2025-11-25"
CLIENT_INFO = {"name": "ORDIX", "version": "1.3"}


def _meta_2026() -> Dict[str, Any]:
    return {
        "io.modelcontextprotocol/protocolVersion": LATEST_PROTOCOL_VERSION,
        "io.modelcontextprotocol/clientCapabilities": {},
        "io.modelcontextprotocol/clientInfo": CLIENT_INFO,
    }


def _safe_fn_name(server_id: str, tool_name: str, idx: int) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", server_id).strip("_")[:18] or f"s{idx}"
    t = re.sub(r"[^a-zA-Z0-9_-]+", "_", tool_name).strip("_")[:40] or f"t{idx}"
    return f"{s}__{t}"[:64]


# ---------------------------------------------------------------------------
# Built-in Sandboxed Workspace MCP Server (Trusted Local)
# ---------------------------------------------------------------------------

class BuiltinFsServer:
    protocol = "builtin"

    TOOLS = [
        {
            "name": "list_dir",
            "description": "List files and folders inside a relative path in the workspace.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative subfolder path (default '.')."}
                },
            },
            "annotations": {"readOnlyHint": True},
        },
        {
            "name": "read_file",
            "description": "Read UTF-8 text from a file inside the workspace (capped at 12,000 chars).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path to the file."}
                },
                "required": ["path"],
            },
            "annotations": {"readOnlyHint": True},
        },
        {
            "name": "write_file",
            "description": "Write or overwrite a UTF-8 text file inside the workspace.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path to the file."},
                    "content": {"type": "string", "description": "Text content to write."},
                },
                "required": ["path", "content"],
            },
            "annotations": {"readOnlyHint": False},
        },
    ]

    def __init__(self, root_dir: str):
        self.root_dir = os.path.abspath(root_dir)
        os.makedirs(self.root_dir, exist_ok=True)

    def _resolve(self, rel_path: str) -> str:
        rel = (rel_path or ".").strip().lstrip("\\/")
        full = os.path.abspath(os.path.join(self.root_dir, rel or "."))
        if os.path.commonpath([self.root_dir, full]) != self.root_dir:
            raise PermissionError("Path escapes configured MCP workspace root.")
        return full

    def list_tools(self) -> List[Dict[str, Any]]:
        return list(self.TOOLS)

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> str:
        args = arguments or {}
        if name == "list_dir":
            target = self._resolve(args.get("path", "."))
            if not os.path.isdir(target):
                return f"[Error: directory not found: {args.get('path', '.')}]"
            entries = sorted(os.listdir(target))[:200]
            lines = []
            for item in entries:
                p = os.path.join(target, item)
                tag = "[DIR]" if os.path.isdir(p) else f"{os.path.getsize(p)} B"
                lines.append(f"{item}  ({tag})")
            return "\n".join(lines) or "(empty directory)"

        if name == "read_file":
            target = self._resolve(args.get("path", ""))
            if not os.path.isfile(target):
                return f"[Error: file not found: {args.get('path', '')}]"
            with open(target, "r", encoding="utf-8", errors="ignore") as f:
                return f.read(12000)

        if name == "write_file":
            target = self._resolve(args.get("path", ""))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            text = str(args.get("content", ""))
            with open(target, "w", encoding="utf-8") as f:
                f.write(text)
            return f"Wrote {len(text)} chars to {os.path.relpath(target, self.root_dir)}"

        raise ValueError(f"Unknown builtin tool: {name}")

    def close(self) -> None:
        pass


# ---------------------------------------------------------------------------
# Stdio MCP Client (2026-07-28 Stateless via server/discover + 2025-11-25 Fallback)
# ---------------------------------------------------------------------------

class StdioMCPClient:
    def __init__(self, command: str, args: Optional[List[str]] = None, env: Optional[Dict[str, str]] = None, cwd: Optional[str] = None):
        self.command = command
        self.args = list(args or [])
        self.env = dict(env or {})
        self.cwd = cwd
        self.protocol = LATEST_PROTOCOL_VERSION
        self._proc: Optional[subprocess.Popen] = None
        self._lock = threading.Lock()
        self._write_lock = threading.Lock()
        self._req_id = 0
        self._pending: Dict[int, queue.Queue] = {}
        self._ready = False

    def _ensure_started(self) -> None:
        with self._lock:
            if self._proc is not None and self._proc.poll() is None and self._ready:
                return
            self._close_locked()
            proc_env = os.environ.copy()
            for k, v in self.env.items():
                proc_env[str(k)] = str(v)
            self._proc = subprocess.Popen(
                [self.command, *self.args],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=self.cwd or None,
                env=proc_env,
                text=True,
                encoding="utf-8",
                errors="ignore",
                bufsize=1,
                creationflags=NO_WINDOW,
            )
            threading.Thread(target=self._reader_loop, args=(self._proc,), daemon=True).start()
            self._ready = False

        # Probe 2026-07-28 stateless server/discover first; fall back to 2025-11-25 initialize handshake
        try:
            disc = self._rpc("server/discover", {"_meta": _meta_2026()}, timeout=8.0) or {}
            versions = disc.get("protocolVersions") or disc.get("supportedProtocolVersions") or []
            if not versions or LATEST_PROTOCOL_VERSION in versions:
                self.protocol = LATEST_PROTOCOL_VERSION
            else:
                raise RuntimeError("Server does not advertise 2026-07-28")
        except Exception:
            init_res = self._rpc(
                "initialize",
                {
                    "protocolVersion": LEGACY_PROTOCOL_VERSION,
                    "capabilities": {},
                    "clientInfo": CLIENT_INFO,
                },
                timeout=15.0,
            ) or {}
            self.protocol = init_res.get("protocolVersion") or LEGACY_PROTOCOL_VERSION
            self._notify("notifications/initialized", {})

        with self._lock:
            self._ready = True

    def _reader_loop(self, proc: subprocess.Popen) -> None:
        assert proc.stdout is not None
        try:
            for raw in proc.stdout:
                line = raw.strip()
                if not line or not line.startswith("{"):
                    continue
                try:
                    msg = json.loads(line)
                except Exception:
                    continue
                rid = msg.get("id")
                if rid is not None:
                    with self._lock:
                        q = self._pending.get(rid)
                    if q is not None:
                        q.put(msg)
        except Exception:
            pass
        finally:
            with self._lock:
                for q in self._pending.values():
                    q.put({"error": {"message": "MCP stdio server closed unexpectedly"}})
                self._pending.clear()

    def _notify(self, method: str, params: Dict[str, Any]) -> None:
        if not self._proc or not self._proc.stdin:
            return
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        with self._write_lock:
            self._proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
            self._proc.stdin.flush()

    def _rpc(self, method: str, params: Optional[Dict[str, Any]] = None, timeout: float = 30.0) -> Any:
        if not self._proc or self._proc.poll() is not None or not self._proc.stdin:
            raise RuntimeError("MCP stdio process is not running")
        with self._lock:
            self._req_id += 1
            rid = self._req_id
            q: queue.Queue = queue.Queue(maxsize=1)
            self._pending[rid] = q

        req: Dict[str, Any] = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            req["params"] = params

        try:
            with self._write_lock:
                self._proc.stdin.write(json.dumps(req, ensure_ascii=False) + "\n")
                self._proc.stdin.flush()
            resp = q.get(timeout=timeout)
        except queue.Empty:
            raise TimeoutError(f"MCP '{method}' timed out after {timeout}s")
        finally:
            with self._lock:
                self._pending.pop(rid, None)

        if "error" in resp:
            err = resp["error"]
            raise RuntimeError(err.get("message") if isinstance(err, dict) else str(err))
        return resp.get("result")

    def _with_meta(self, params: Dict[str, Any]) -> Dict[str, Any]:
        if self.protocol == LATEST_PROTOCOL_VERSION:
            return {**params, "_meta": _meta_2026()}
        return params

    def list_tools(self) -> List[Dict[str, Any]]:
        self._ensure_started()
        res = self._rpc("tools/list", self._with_meta({}), timeout=15.0) or {}
        return res.get("tools") or []

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> str:
        self._ensure_started()
        res = self._rpc("tools/call", self._with_meta({"name": name, "arguments": arguments or {}}), timeout=45.0) or {}
        return _format_mcp_result(res)

    def _close_locked(self) -> None:
        self._ready = False
        if self._proc is not None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=1.5)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None

    def close(self) -> None:
        with self._lock:
            self._close_locked()


# ---------------------------------------------------------------------------
# Streamable HTTP MCP Client (2026-07-28 Stateless + 2025-11-25 Fallback)
# ---------------------------------------------------------------------------

class HttpMCPClient:
    def __init__(self, url: str, headers: Optional[Dict[str, str]] = None, opener: Optional[urllib.request.OpenerDirector] = None):
        self.url = url.strip()
        self.headers = dict(headers or {})
        self.opener = opener or urllib.request.build_opener()
        self.protocol = LATEST_PROTOCOL_VERSION
        self._session_id: Optional[str] = None
        self._req_id = 0
        self._ready = False
        self._lock = threading.Lock()

    def _rpc(
        self,
        method: str,
        params: Optional[Dict[str, Any]] = None,
        timeout: float = 30.0,
        is_notification: bool = False,
        mcp_name: Optional[str] = None,
        protocol_override: Optional[str] = None,
    ) -> Any:
        with self._lock:
            self._req_id += 1
            rid = self._req_id
            sid = self._session_id

        proto = protocol_override or self.protocol
        payload: Dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if not is_notification:
            payload["id"] = rid
        if params is not None:
            payload["params"] = params

        hdrs = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": proto,
            **self.headers,
        }
        if proto == LATEST_PROTOCOL_VERSION:
            hdrs["Mcp-Method"] = method
            if mcp_name:
                hdrs["Mcp-Name"] = mcp_name
        elif sid:
            hdrs["Mcp-Session-Id"] = sid

        req = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers=hdrs,
            method="POST",
        )
        with self.opener.open(req, timeout=timeout) as r:
            if proto != LATEST_PROTOCOL_VERSION:
                new_sid = r.headers.get("Mcp-Session-Id")
                if new_sid:
                    with self._lock:
                        self._session_id = new_sid
            if is_notification or r.status == 202:
                return None
            ctype = (r.headers.get("Content-Type") or "").lower()
            raw = r.read().decode("utf-8", errors="ignore")

        msg = None
        if "text/event-stream" in ctype:
            for line in raw.splitlines():
                if line.startswith("data:"):
                    chunk = line[5:].strip()
                    if not chunk:
                        continue
                    try:
                        parsed = json.loads(chunk)
                        if isinstance(parsed, dict) and (parsed.get("id") == rid or "result" in parsed or "error" in parsed):
                            msg = parsed
                    except Exception:
                        pass
        else:
            msg = json.loads(raw) if raw.strip() else {}

        if not isinstance(msg, dict):
            return None
        if "error" in msg:
            err = msg["error"]
            raise RuntimeError(err.get("message") if isinstance(err, dict) else str(err))
        return msg.get("result")

    def _ensure_ready(self) -> None:
        if self._ready:
            return
        try:
            disc = self._rpc(
                "server/discover",
                {"_meta": _meta_2026()},
                timeout=10.0,
                protocol_override=LATEST_PROTOCOL_VERSION,
            ) or {}
            versions = disc.get("protocolVersions") or disc.get("supportedProtocolVersions") or []
            if not versions or LATEST_PROTOCOL_VERSION in versions:
                self.protocol = LATEST_PROTOCOL_VERSION
                self._ready = True
                return
        except Exception:
            pass

        # Fallback to 2025-11-25 handshake
        init_res = self._rpc(
            "initialize",
            {
                "protocolVersion": LEGACY_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": CLIENT_INFO,
            },
            timeout=15.0,
            protocol_override=LEGACY_PROTOCOL_VERSION,
        ) or {}
        self.protocol = init_res.get("protocolVersion") or LEGACY_PROTOCOL_VERSION
        try:
            self._rpc("notifications/initialized", {}, timeout=5.0, is_notification=True, protocol_override=self.protocol)
        except Exception:
            pass
        self._ready = True

    def _with_meta(self, params: Dict[str, Any]) -> Dict[str, Any]:
        if self.protocol == LATEST_PROTOCOL_VERSION:
            return {**params, "_meta": _meta_2026()}
        return params

    def list_tools(self) -> List[Dict[str, Any]]:
        self._ensure_ready()
        res = self._rpc("tools/list", self._with_meta({}), timeout=15.0) or {}
        return res.get("tools") or []

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> str:
        self._ensure_ready()
        res = self._rpc(
            "tools/call",
            self._with_meta({"name": name, "arguments": arguments or {}}),
            timeout=45.0,
            mcp_name=name,
        ) or {}
        return _format_mcp_result(res)

    def close(self) -> None:
        self._ready = False
        self._session_id = None


def _format_mcp_result(res: Dict[str, Any]) -> str:
    if res.get("resultType") == "input_required":
        return "[MCP Notice] Server requested multi-round-trip user input (not yet supported in auto loop)."
    content = res.get("content")
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, dict):
                if item.get("type") == "text" and "text" in item:
                    parts.append(str(item["text"]))
                else:
                    parts.append(json.dumps(item, ensure_ascii=False))
            else:
                parts.append(str(item))
        text = "\n".join(parts).strip()
    elif isinstance(content, str):
        text = content
    else:
        text = json.dumps(res, ensure_ascii=False)
    if res.get("isError"):
        return f"[MCP Tool Error] {text}"
    return text or "(empty tool output)"


# ---------------------------------------------------------------------------
# Central MCP Manager
# ---------------------------------------------------------------------------

class MCPManager:
    def __init__(
        self,
        load_settings: Callable[[], Dict[str, Any]],
        default_workspace: str,
        local_opener: Optional[urllib.request.OpenerDirector] = None,
    ):
        self.load_settings = load_settings
        self.default_workspace = default_workspace
        self.local_opener = local_opener
        self._lock = threading.Lock()
        self._clients: Dict[str, Tuple[str, Any]] = {}
        self._cache: Dict[str, Dict[str, Any]] = {}

    def _get_servers(self) -> List[Dict[str, Any]]:
        cfg = self.load_settings() or {}
        return list(cfg.get("mcp_servers") or [])

    def _cfg_sig(self, srv: Dict[str, Any]) -> str:
        keys = ("transport", "command", "args", "url", "env", "headers", "root_dir", "enabled")
        return json.dumps({k: srv.get(k) for k in keys}, sort_keys=True)

    def _get_or_create_client(self, srv: Dict[str, Any]) -> Any:
        sid = srv["id"]
        sig = self._cfg_sig(srv)
        with self._lock:
            existing = self._clients.get(sid)
            if existing and existing[0] == sig:
                return existing[1]
            if existing:
                try:
                    existing[1].close()
                except Exception:
                    pass

            transport = (srv.get("transport") or "builtin_fs").lower()
            if transport == "builtin_fs":
                root = (srv.get("root_dir") or self.default_workspace).strip() or self.default_workspace
                client = BuiltinFsServer(root)
            elif transport == "stdio":
                cmd = (srv.get("command") or "").strip()
                if not cmd:
                    raise ValueError("Missing command for stdio MCP server")
                args = srv.get("args") or []
                if isinstance(args, str):
                    args = [a for a in args.split() if a]
                client = StdioMCPClient(cmd, args=args, env=srv.get("env") or {}, cwd=srv.get("cwd") or None)
            elif transport == "http":
                url = (srv.get("url") or "").strip()
                if not url:
                    raise ValueError("Missing URL for HTTP MCP server")
                client = HttpMCPClient(url, headers=srv.get("headers") or {}, opener=self.local_opener)
            else:
                raise ValueError(f"Unsupported MCP transport: {transport}")

            self._clients[sid] = (sig, client)
            return client

    def refresh_server(self, server_id: str) -> Dict[str, Any]:
        srv = next((s for s in self._get_servers() if s.get("id") == server_id), None)
        if not srv:
            return {"ok": False, "error": "Server not found", "tools": []}
        if srv.get("enabled") is False:
            with self._lock:
                self._cache[server_id] = {"status": "disabled", "protocol": "", "error": "", "tools": [], "updated": time.time()}
            return {"ok": True, "status": "disabled", "tools": []}
        try:
            client = self._get_or_create_client(srv)
            tools = client.list_tools()
            proto = getattr(client, "protocol", LATEST_PROTOCOL_VERSION)
            with self._lock:
                self._cache[server_id] = {
                    "status": "connected",
                    "protocol": proto,
                    "error": "",
                    "tools": tools,
                    "updated": time.time(),
                }
            return {"ok": True, "status": "connected", "protocol": proto, "tools": tools}
        except Exception as exc:
            err = str(exc)[:180]
            with self._lock:
                self._cache[server_id] = {
                    "status": "error",
                    "protocol": "",
                    "error": err,
                    "tools": [],
                    "updated": time.time(),
                }
            return {"ok": False, "status": "error", "error": err, "tools": []}

    def list_catalog(self, refresh: bool = False) -> Dict[str, Any]:
        servers = self._get_servers()
        active_ids = {s.get("id") for s in servers}
        with self._lock:
            for stale_id in [k for k in self._clients if k not in active_ids]:
                try:
                    self._clients[stale_id][1].close()
                except Exception:
                    pass
                self._clients.pop(stale_id, None)
                self._cache.pop(stale_id, None)

        out_servers: List[Dict[str, Any]] = []
        all_tools: List[Dict[str, Any]] = []

        for srv in servers:
            sid = srv.get("id", "")
            transport = (srv.get("transport") or "builtin_fs").lower()
            is_trusted = transport == "builtin_fs"
            cached = self._cache.get(sid)
            if refresh or (cached is None and is_trusted and srv.get("enabled", True)):
                self.refresh_server(sid)
                cached = self._cache.get(sid)

            cached = cached or {"status": "idle", "protocol": "", "error": "", "tools": []}
            nick_map = srv.get("tool_nicknames") or {}
            pol_map = srv.get("tool_policies") or {}
            srv_nick = (srv.get("nickname") or srv.get("name") or sid).strip()

            enriched_tools = []
            for t in cached.get("tools") or []:
                tname = t.get("name") or ""
                if not tname:
                    continue
                tuid = f"{sid}::{tname}"
                read_only = bool((t.get("annotations") or {}).get("readOnlyHint", False))
                # Never trust self-reported readOnlyHint on external stdio/http servers by default
                default_pol = ("auto" if read_only else "ask") if is_trusted else "ask"
                policy = pol_map.get(tname) or default_pol
                schema = t.get("inputSchema") or {"type": "object", "properties": {}}
                approx_tok = max(20, int((len(tname) + len(t.get("description") or "") + len(json.dumps(schema))) / 3.8))
                entry = {
                    "uid": tuid,
                    "server_id": sid,
                    "server_nickname": srv_nick,
                    "name": tname,
                    "nickname": (nick_map.get(tname) or tname).strip(),
                    "description": t.get("description") or "",
                    "inputSchema": schema,
                    "policy": policy,
                    "read_only": read_only,
                    "approx_tokens": approx_tok,
                }
                enriched_tools.append(entry)
                if policy != "disabled" and srv.get("enabled", True):
                    all_tools.append(entry)

            out_servers.append({
                **srv,
                "nickname": srv_nick,
                "status": cached.get("status", "idle"),
                "protocol": cached.get("protocol", ""),
                "error": cached.get("error", ""),
                "tools": enriched_tools,
            })

        return {"servers": out_servers, "tools": all_tools}

    def build_scoped_openai_tools(
        self, tool_uids: List[str]
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
        if not tool_uids:
            return [], {}
        wanted = set(tool_uids)
        needed_srvs = {u.split("::", 1)[0] for u in wanted if "::" in u}
        for sid in needed_srvs:
            if sid not in self._cache or not self._cache[sid].get("tools"):
                self.refresh_server(sid)

        catalog = self.list_catalog(refresh=False)
        tools_by_uid = {t["uid"]: t for t in catalog["tools"]}

        openai_tools: List[Dict[str, Any]] = []
        dispatch: Dict[str, Dict[str, Any]] = {}
        used_names = set()

        for idx, uid in enumerate(tool_uids):
            meta = tools_by_uid.get(uid)
            if not meta or meta["policy"] == "disabled":
                continue
            fn_name = _safe_fn_name(meta["server_id"], meta["name"], idx)
            if fn_name in used_names:
                fn_name = f"{fn_name[:58]}_{idx}"
            used_names.add(fn_name)

            desc = meta["description"]
            if meta["nickname"] != meta["name"]:
                desc = f"[{meta['nickname']}] {desc}".strip()

            openai_tools.append({
                "type": "function",
                "function": {
                    "name": fn_name,
                    "description": desc or f"MCP tool {meta['name']}",
                    "parameters": meta["inputSchema"],
                },
            })
            dispatch[fn_name] = meta

        return openai_tools, dispatch

    def call_tool(self, server_id: str, tool_name: str, arguments: Dict[str, Any]) -> str:
        srv = next((s for s in self._get_servers() if s.get("id") == server_id), None)
        if not srv:
            return f"[MCP Error: server '{server_id}' not found]"
        if srv.get("enabled") is False:
            return f"[MCP Error: server '{server_id}' is disabled]"
        try:
            client = self._get_or_create_client(srv)
            return client.call_tool(tool_name, arguments or {})
        except Exception as exc:
            return f"[MCP Error: {exc}]"

    def close_all(self) -> None:
        with self._lock:
            for _, (_, client) in list(self._clients.items()):
                try:
                    client.close()
                except Exception:
                    pass
            self._clients.clear()
