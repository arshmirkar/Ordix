"""
ORDIX Server-Side Background Run Manager, MCP Tool Loop & Strict Commit Engine (v1.3)
"""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.request
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import logic_engine as le


def _parse_json_maybe(val: Any) -> Optional[Dict[str, Any]]:
    if isinstance(val, dict):
        return val
    if not isinstance(val, str):
        return None
    s = val.strip()
    if not s:
        return None
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", s, re.IGNORECASE)
    if m:
        s = m.group(1).strip()
    try:
        parsed = json.loads(s)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        start, end = s.find("{"), s.rfind("}")
        if start != -1 and end > start:
            try:
                parsed = json.loads(s[start : end + 1])
                return parsed if isinstance(parsed, dict) else None
            except Exception:
                pass
    return None


def _fallback_commit_logs(
    actor_label: str,
    assistant_output: str,
    spec: Dict[str, Any],
    reason: str,
) -> List[str]:
    notes: List[str] = []
    excerpt = (assistant_output or "").strip()[:3000]
    if not excerpt:
        return [f"Logic commit failed closed ({reason})"]
    for b in spec.get("bindings", []):
        if b["op"] == "log_write":
            c = le.LogStore(b["store_id"]).add_commit(
                actor_label, excerpt, overwrite=bool(b.get("overwrite", False))
            )
            if c:
                notes.append(f"[fallback] Log '{b['name']}': +{c['id']} ({c['tokens']}t; {reason})")
    if not notes:
        return [f"Logic commit failed closed ({reason})"]
    return notes


def run_structured_logic_commit(
    node: Dict[str, Any],
    base_prompt: str,
    assistant_output: str,
    spec: Dict[str, Any],
    desired_ctx: int,
    local_opener: urllib.request.OpenerDirector,
) -> List[str]:
    kind = node.get("kind")
    model_api_id = node.get("model_id") or node.get("title", "")
    actor_label = (node.get("nickname") or node.get("title") or "model").strip()
    max_ctx_chars = max(1200, min(8000, int(desired_ctx * 1.4)))
    commit_max_tokens = min(1024, max(256, desired_ctx // 4))

    messages = [
        {"role": "user", "content": (base_prompt or "")[:max_ctx_chars]},
        {"role": "assistant", "content": (assistant_output or "")[:max_ctx_chars]},
        {"role": "user", "content": spec["instruction"]},
    ]

    if kind == "ollama":
        try:
            req = urllib.request.Request(
                f"{node['url']}/api/chat",
                data=json.dumps({
                    "model": model_api_id,
                    "messages": messages,
                    "format": spec["schema"],
                    "stream": False,
                    "options": {
                        "temperature": 0.0,
                        "num_ctx": desired_ctx,
                        "num_predict": commit_max_tokens,
                    },
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with local_opener.open(req, timeout=60) as r:
                res = json.loads(r.read().decode("utf-8"))
                parsed = _parse_json_maybe((res.get("message") or {}).get("content"))
                if le.validate_commit_payload(parsed, spec):
                    notes = le.apply_structured_commit(actor_label, parsed, spec)
                    return [f"[ollama-schema] {n}" for n in notes] or ["[ollama-schema] No new entries"]
            return _fallback_commit_logs(actor_label, assistant_output, spec, "ollama schema mismatch")
        except Exception as exc:
            return _fallback_commit_logs(actor_label, assistant_output, spec, f"ollama: {str(exc)[:60]}")

    modes = ["tools", "json_schema"]
    if kind == "llamacpp_router":
        modes.append("gbnf")

    last_err = ""
    for mode in modes:
        payload: Dict[str, Any] = {
            "model": model_api_id,
            "messages": messages,
            "temperature": 0.0,
            "max_tokens": commit_max_tokens,
            "stream": False,
        }
        if kind == "llamacpp_router":
            payload["reasoning_budget"] = 0
            payload["chat_template_kwargs"] = {"enable_thinking": False}

        if mode == "tools":
            payload["tools"] = [{
                "type": "function",
                "function": {
                    "name": "ordix_commit",
                    "description": "Commit structured Log and Ledger updates.",
                    "parameters": spec["schema"],
                },
            }]
            payload["tool_choice"] = "required"
        elif mode == "json_schema":
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "ordix_commit",
                    "strict": True,
                    "schema": spec["schema"],
                },
            }
        elif mode == "gbnf":
            payload["grammar"] = spec["gbnf"]

        try:
            req = urllib.request.Request(
                f"{node['url']}/v1/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with local_opener.open(req, timeout=60) as r:
                res = json.loads(r.read().decode("utf-8"))
                msg = (res.get("choices") or [{}])[0].get("message") or {}
                parsed = None
                if mode == "tools":
                    tcs = msg.get("tool_calls") or []
                    if tcs:
                        fn = tcs[0].get("function") or {}
                        parsed = _parse_json_maybe(fn.get("arguments"))
                    if parsed is None:
                        parsed = _parse_json_maybe(msg.get("content"))
                else:
                    parsed = _parse_json_maybe(msg.get("content"))

                if le.validate_commit_payload(parsed, spec):
                    notes = le.apply_structured_commit(actor_label, parsed, spec)
                    return [f"[{mode}] {n}" for n in notes] or [f"[{mode}] No new entries"]
                last_err = f"{mode}: empty or invalid schema"
        except Exception as exc:
            last_err = f"{mode}: {str(exc)[:60]}"

    return _fallback_commit_logs(actor_label, assistant_output, spec, last_err)


class RunManager:
    """Thread-safe server-side pipeline runner shared by /home and /chat."""

    def __init__(
        self,
        *,
        load_state: Callable[[], Dict[str, Any]],
        load_settings: Callable[[], Dict[str, Any]],
        chat_store: Any,
        model_telemetry: Dict[str, Dict[str, Any]],
        local_opener: urllib.request.OpenerDirector,
        central_brain_name: str,
        ensure_central_brain: Callable[[], None],
        get_brain_prompt: Callable[[str], str],
        append_learned_knowledge: Callable[[str, str, str], None],
        node_context_limit: Callable[[Dict[str, Any], Optional[Dict[str, Any]]], int],
        is_usb_model_running: Callable[[str, int], bool],
        same_underlying_model: Callable[[Optional[Dict[str, Any]], Optional[Dict[str, Any]]], bool],
        unload_other_live_models: Callable[[Dict[str, Any]], List[str]],
        load_model_into_vram: Callable[[Dict[str, Any]], Tuple[bool, str]],
        unload_model_from_vram: Callable[[Dict[str, Any]], None],
        resolve_logic_nodes: Callable[[Optional[List[str]]], List[Dict[str, Any]]],
        save_cursor_updates: Callable[[List[Dict[str, Any]]], None],
        mcp_manager: Any = None,
    ):
        self.load_state = load_state
        self.load_settings = load_settings
        self.chat_store = chat_store
        self.model_telemetry = model_telemetry
        self.local_opener = local_opener
        self.central_brain_name = central_brain_name
        self.ensure_central_brain = ensure_central_brain
        self.get_brain_prompt = get_brain_prompt
        self.append_learned_knowledge = append_learned_knowledge
        self.node_context_limit = node_context_limit
        self.is_usb_model_running = is_usb_model_running
        self.same_underlying_model = same_underlying_model
        self.unload_other_live_models = unload_other_live_models
        self.load_model_into_vram = load_model_into_vram
        self.unload_model_from_vram = unload_model_from_vram
        self.resolve_logic_nodes = resolve_logic_nodes
        self.save_cursor_updates = save_cursor_updates
        self.mcp_manager = mcp_manager

        self.lock = threading.Lock()
        self.cond = threading.Condition(self.lock)
        self._approval_event = threading.Event()
        self._approval_decision: Dict[str, Any] = {}
        self._run_allowed_tools: set[str] = set()

        self.active_run: Dict[str, Any] = {
            "run_id": None,
            "status": "idle",
            "chat_id": None,
            "prompt": "",
            "node_status": {},
            "node_outputs": {},
            "active_edges": [],
            "toll_progress": {},
            "pending_approval": None,
            "steps_log": [],
            "swarm": [],
            "current_output": "",
            "status_text": "Ready",
            "speed": 0.0,
            "turn_tokens": 0,
            "seq": 0,
        }
        self._cached_seq: int = -1
        self._cached_sse: bytes = b""

    def _serialize_locked(self) -> Tuple[int, bytes]:
        seq = self.active_run["seq"]
        if seq != self._cached_seq:
            self._cached_sse = (
                f"data: {json.dumps(self.active_run, ensure_ascii=False)}\n\n"
            ).encode("utf-8")
            self._cached_seq = seq
        return seq, self._cached_sse

    def _update(self, run_id: Optional[str] = None, **kwargs: Any) -> None:
        with self.cond:
            if run_id is not None and self.active_run["run_id"] != run_id:
                return
            self.active_run.update(kwargs)
            self.active_run["seq"] += 1
            self.cond.notify_all()

    def _mutate(self, fn: Callable[[Dict[str, Any]], None], run_id: Optional[str] = None) -> None:
        with self.cond:
            if run_id is not None and self.active_run["run_id"] != run_id:
                return
            fn(self.active_run)
            self.active_run["seq"] += 1
            self.cond.notify_all()

    def get_snapshot(self) -> Dict[str, Any]:
        with self.lock:
            return json.loads(json.dumps(self.active_run))

    def stop(self) -> None:
        self._approval_decision = {"action": "deny"}
        self._approval_event.set()
        self._update(
            status="stopped",
            active_edges=[],
            pending_approval=None,
            status_text="Stopped via Ans Now",
        )

    def resolve_approval(self, approval_id: str, action: str) -> bool:
        with self.lock:
            pa = self.active_run.get("pending_approval")
            if not pa or pa.get("approval_id") != approval_id:
                return False
        self._approval_decision = {"approval_id": approval_id, "action": action}
        self._approval_event.set()
        return True

    def _request_approval(
        self,
        run_id: str,
        node: Dict[str, Any],
        tool_meta: Dict[str, Any],
        arguments: Dict[str, Any],
    ) -> str:
        approval_id = f"apr_{uuid.uuid4().hex[:8]}"
        nid = node["id"]
        disp = (node.get("nickname") or "").strip() or node.get("title") or "Model"
        self._approval_event.clear()
        self._approval_decision = {}

        def _set_pending(ar: Dict[str, Any]):
            ar["node_status"][nid] = "approval"
            ar["status_text"] = f"⏸ Approval needed: {tool_meta['nickname']}"
            ar["pending_approval"] = {
                "approval_id": approval_id,
                "run_id": run_id,
                "node_id": nid,
                "node_name": disp,
                "server_id": tool_meta["server_id"],
                "server_nickname": tool_meta["server_nickname"],
                "tool_uid": tool_meta["uid"],
                "tool_name": tool_meta["name"],
                "tool_nickname": tool_meta["nickname"],
                "arguments": arguments,
            }

        self._mutate(_set_pending, run_id=run_id)

        while not self._approval_event.wait(timeout=0.4):
            if self._is_aborted(run_id):
                self._update(run_id, pending_approval=None)
                return "deny"

        action = (self._approval_decision.get("action") or "deny").lower()

        def _clear_pending(ar: Dict[str, Any]):
            ar["pending_approval"] = None
            ar["node_status"][nid] = "working"

        self._mutate(_clear_pending, run_id=run_id)
        return action

    def stream_sse(self, handler: Any) -> None:
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
        handler.send_header("Cache-Control", "no-cache")
        handler.send_header("Connection", "keep-alive")
        handler.end_headers()
        last_seq = -1
        try:
            while True:
                timed_out = False
                payload_bytes = b""
                with self.cond:
                    if self.active_run["seq"] == last_seq:
                        timed_out = not self.cond.wait(timeout=4.0)
                    if not timed_out:
                        last_seq, payload_bytes = self._serialize_locked()
                if timed_out:
                    handler.wfile.write(b": ping\n\n")
                else:
                    handler.wfile.write(payload_bytes)
                handler.wfile.flush()
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError, OSError):
            pass

    def _is_superseded(self, run_id: str) -> bool:
        with self.lock:
            return self.active_run["run_id"] != run_id

    def _is_aborted(self, run_id: str) -> bool:
        with self.lock:
            return self.active_run["run_id"] != run_id or self.active_run["status"] == "stopped"

    def _run_step(
        self,
        run_id: str,
        node: Dict[str, Any],
        prompt: str,
        role: str,
        image: Optional[str],
        next_node: Optional[Dict[str, Any]],
        learn_mode: bool,
        hot_load_on: bool,
        read_logic_ids: List[str],
        write_logic_ids: List[str],
        swarm_idx: int,
    ) -> Tuple[str, str, Dict[str, Any]]:
        self.ensure_central_brain()
        cfg = self.load_settings()
        fast_mode = cfg.get("fast_mode", True)

        core_rules = self.get_brain_prompt(self.central_brain_name)
        brain_rules = self.get_brain_prompt(role)
        combined_rules = "\n\n".join(
            x for x in [core_rules, brain_rules if role.upper() != self.central_brain_name else ""] if x
        ).strip()

        if learn_mode:
            target_brain = role or self.central_brain_name
            sys_prefix = (
                f"You are training the '{target_brain}' Markdown knowledge brain.\n"
                f"Existing brain memory:\n{self.get_brain_prompt(target_brain)}\n\n"
                "Synthesize clear, structured, reusable Markdown rules, facts, and patterns."
            ).strip()
        else:
            sys_prefix = (
                f"Active Brain Rules ({role or self.central_brain_name}):\n{combined_rules}".strip()
                if combined_rules else ""
            )

        base_prompt = prompt
        read_logic_nodes = self.resolve_logic_nodes(read_logic_ids)
        write_logic_nodes = self.resolve_logic_nodes(write_logic_ids)
        if not learn_mode and (read_logic_nodes or write_logic_nodes):
            prompt, cursor_changed = le.apply_step_logic_pre(
                prompt, read_logic_nodes, write_logic_nodes, strict_mode=True
            )
            if cursor_changed:
                self.save_cursor_updates(read_logic_nodes)

        no_think_hint = "/no_think\n" if fast_mode else ""
        full_prompt = f"{no_think_hint}{sys_prefix}\n\nInput:\n{prompt}".strip()

        if node.get("demo"):
            out_demo = f"[{role or self.central_brain_name}] Processed: '{base_prompt[:80]}'"
            self._mutate(lambda ar: (
                ar.__setitem__("current_output", out_demo),
                ar["swarm"][swarm_idx].__setitem__("output", out_demo),
            ), run_id=run_id)
            demo_notes: List[str] = []
            if not learn_mode and write_logic_nodes:
                spec = le.build_commit_spec(read_logic_nodes, write_logic_nodes)
                if spec:
                    demo_notes = _fallback_commit_logs(
                        node.get("nickname") or node.get("title") or "Demo", out_demo, spec, "demo"
                    )
            return out_demo, " • ".join(demo_notes), {"tok_per_sec": 0, "tokens": len(out_demo.split())}

        lifecycle_notes: List[str] = []
        kind = node.get("kind")
        mid = node.get("model_id") or node.get("title", "")
        desired_ctx = self.node_context_limit(node, cfg)
        max_out_tokens = max(128, desired_ctx - min(1024, desired_ctx // 3))

        actually_live = (
            self.is_usb_model_running(mid, desired_ctx)
            if kind == "llamacpp_router"
            else bool(node.get("live"))
        )
        if not actually_live:
            if not hot_load_on:
                msg = f"[Standby: Hot Load is OFF — load '{node['title']}' on Home or turn Hot Load ON]"
                return msg, "", {"tok_per_sec": 0, "tokens": 0}
            dropped = self.unload_other_live_models(node)
            if dropped:
                lifecycle_notes.append(f"Hot-unloaded {', '.join(dropped)}")
            self._update(run_id, status_text=f"⚡ Loading {node['title']} (-c {desired_ctx})...")
            ok, err = self.load_model_into_vram(node)
            if not ok:
                return f"[Load Error: {err}]", "", {"tok_per_sec": 0, "tokens": 0}
            node["live"] = True
            lifecycle_notes.append(f"Hot-loaded {node['title']} (-c {desired_ctx})")

        self._update(run_id, status_text=f"Streaming {node['title']}...", current_output="")
        model_api_id = node.get("model_id") or node["title"]
        t0 = time.perf_counter()
        full_out: List[str] = []
        reasoning_out: List[str] = []
        gen_tokens = 0
        last_ping = 0.0
        last_emit = 0.0

        def _flush_stream(force: bool = False) -> None:
            nonlocal last_emit
            now = time.monotonic()
            if force or (now - last_emit >= 0.08):
                last_emit = now
                joined = "".join(full_out)
                self._mutate(lambda ar, j=joined: (
                    ar.__setitem__("current_output", j),
                    ar["swarm"][swarm_idx].__setitem__("output", j),
                ), run_id=run_id)

        scoped_uids = [] if learn_mode else list(node.get("mcp_tools") or [])
        openai_tools, tool_dispatch = (
            self.mcp_manager.build_scoped_openai_tools(scoped_uids)
            if (self.mcp_manager and scoped_uids)
            else ([], {})
        )
        max_hops = max(1, min(15, int(node.get("max_tool_hops") or 5)))

        def _execute_tool_calls(calls: List[Dict[str, Any]], msgs: List[Dict[str, Any]], is_ollama: bool) -> None:
            for tc in calls:
                if self._is_aborted(run_id):
                    break
                tc_id = tc.get("id") or f"call_{uuid.uuid4().hex[:6]}"
                fn_obj = tc.get("function") or {}
                fn_name = fn_obj.get("name") or ""
                raw_args = fn_obj.get("arguments")
                if isinstance(raw_args, dict):
                    args_dict = raw_args
                elif isinstance(raw_args, str) and raw_args.strip():
                    args_dict = _parse_json_maybe(raw_args) or {}
                else:
                    args_dict = {}

                meta = tool_dispatch.get(fn_name)
                if not meta:
                    result_text = f"[MCP Error: unknown or unauthorized tool '{fn_name}']"
                    label = fn_name
                else:
                    label = meta["nickname"]
                    pol = meta.get("policy", "ask")
                    allowed = (pol == "auto") or (meta["uid"] in self._run_allowed_tools)
                    if pol == "disabled":
                        result_text = f"[MCP Error: tool '{label}' is disabled]"
                    else:
                        if not allowed:
                            decision = self._request_approval(run_id, node, meta, args_dict)
                            if decision == "allow_run":
                                self._run_allowed_tools.add(meta["uid"])
                                allowed = True
                            elif decision == "allow":
                                allowed = True
                        if not allowed:
                            result_text = f"User denied permission to run '{label}'."
                        else:
                            self._update(run_id, status_text=f"🔧 Running {label}...")
                            result_text = self.mcp_manager.call_tool(meta["server_id"], meta["name"], args_dict)

                cap = max(1200, min(6000, desired_ctx))
                if len(result_text) > cap:
                    result_text = result_text[:cap] + "\n...[truncated]"

                trace_line = f"🔧 {label}({json.dumps(args_dict, ensure_ascii=False)[:140]}) → {result_text[:180]}"
                self._mutate(lambda ar, tl=trace_line: ar["steps_log"].append(tl), run_id=run_id)

                if is_ollama:
                    msgs.append({"role": "tool", "content": result_text})
                else:
                    msgs.append({"role": "tool", "tool_call_id": tc_id, "name": fn_name, "content": result_text})

        try:
            if kind in ("openai", "lmstudio", "llamacpp_router"):
                content: Any = (
                    [{"type": "text", "text": full_prompt}, {"type": "image_url", "image_url": {"url": image}}]
                    if image
                    else full_prompt
                )
                messages: List[Dict[str, Any]] = [{"role": "user", "content": content}]
                total_passes = (max_hops + 1) if openai_tools else 1

                for hop in range(total_passes):
                    if self._is_aborted(run_id):
                        break
                    allow_tools_this_hop = bool(openai_tools) and (hop < max_hops)
                    hop_out: List[str] = []
                    tc_accum: Dict[int, Dict[str, Any]] = {}
                    payload: Dict[str, Any] = {
                        "model": model_api_id,
                        "messages": messages,
                        "max_tokens": max_out_tokens,
                        "stream": True,
                    }
                    if allow_tools_this_hop:
                        payload["tools"] = openai_tools
                        payload["tool_choice"] = "auto"
                    if fast_mode and kind == "llamacpp_router":
                        payload["reasoning_budget"] = 0
                        payload["chat_template_kwargs"] = {"enable_thinking": False}

                    req = urllib.request.Request(
                        f"{node['url']}/v1/chat/completions",
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with self.local_opener.open(req, timeout=180) as r:
                        for raw_line in r:
                            if self._is_aborted(run_id):
                                break
                            line = raw_line.decode("utf-8", errors="ignore").strip()
                            if not line.startswith("data:"):
                                continue
                            data_str = line[5:].strip()
                            if data_str == "[DONE]":
                                break
                            try:
                                chunk = json.loads(data_str)
                                delta = (chunk.get("choices") or [{}])[0].get("delta") or {}
                                tok = delta.get("content") or ""
                                rtok = delta.get("reasoning_content") or ""
                                for tc_delta in (delta.get("tool_calls") or []):
                                    idx_tc = int(tc_delta.get("index", 0))
                                    slot = tc_accum.setdefault(
                                        idx_tc,
                                        {"id": "", "type": "function", "function": {"name": "", "arguments": ""}},
                                    )
                                    if tc_delta.get("id"):
                                        slot["id"] = tc_delta["id"]
                                    fn_d = tc_delta.get("function") or {}
                                    if fn_d.get("name"):
                                        slot["function"]["name"] += fn_d["name"]
                                    if fn_d.get("arguments"):
                                        slot["function"]["arguments"] += fn_d["arguments"]
                                if tok:
                                    hop_out.append(tok)
                                    full_out.append(tok)
                                    gen_tokens += 1
                                    _flush_stream(False)
                                elif rtok:
                                    reasoning_out.append(rtok)
                                    gen_tokens += 1
                                    now = time.monotonic()
                                    if now - last_ping > 0.7:
                                        last_ping = now
                                        self._update(run_id, status_text=f"🧠 Thinking ({len(reasoning_out)} tok)...")
                            except Exception:
                                pass

                    ordered_calls = [tc_accum[k] for k in sorted(tc_accum)] if tc_accum else []
                    if not ordered_calls or not allow_tools_this_hop:
                        break

                    assistant_text = "".join(hop_out)
                    messages.append({
                        "role": "assistant",
                        "content": assistant_text or None,
                        "tool_calls": ordered_calls,
                    })
                    _execute_tool_calls(ordered_calls, messages, is_ollama=False)
                    full_out.clear()
                    self._update(run_id, status_text=f"Streaming {node['title']} (hop {hop + 2})...")

            elif kind == "ollama":
                if openai_tools:
                    o_msgs: List[Dict[str, Any]] = [{"role": "user", "content": full_prompt}]
                    if image:
                        o_msgs[0]["images"] = [image.split(",", 1)[1] if "," in image else image]
                    for hop in range(max_hops + 1):
                        if self._is_aborted(run_id):
                            break
                        allow_tools_this_hop = hop < max_hops
                        hop_out = []
                        hop_calls: List[Dict[str, Any]] = []
                        payload = {
                            "model": model_api_id,
                            "messages": o_msgs,
                            "keep_alive": "10m",
                            "stream": True,
                            "options": {"num_ctx": desired_ctx, "num_predict": max_out_tokens},
                        }
                        if allow_tools_this_hop:
                            payload["tools"] = openai_tools
                        req = urllib.request.Request(
                            f"{node['url']}/api/chat",
                            data=json.dumps(payload).encode("utf-8"),
                            headers={"Content-Type": "application/json"},
                            method="POST",
                        )
                        with self.local_opener.open(req, timeout=180) as r:
                            for raw_line in r:
                                if self._is_aborted(run_id):
                                    break
                                line = raw_line.decode("utf-8", errors="ignore").strip()
                                if not line:
                                    continue
                                try:
                                    chunk = json.loads(line)
                                    msg_c = chunk.get("message") or {}
                                    if msg_c.get("tool_calls"):
                                        hop_calls.extend(msg_c["tool_calls"])
                                    tok = msg_c.get("content") or ""
                                    if tok:
                                        hop_out.append(tok)
                                        full_out.append(tok)
                                        gen_tokens += 1
                                        _flush_stream(False)
                                except Exception:
                                    pass
                        if not hop_calls or not allow_tools_this_hop:
                            break
                        o_msgs.append({"role": "assistant", "content": "".join(hop_out), "tool_calls": hop_calls})
                        _execute_tool_calls(hop_calls, o_msgs, is_ollama=True)
                        full_out.clear()
                        self._update(run_id, status_text=f"Streaming {node['title']} (hop {hop + 2})...")
                else:
                    payload = {
                        "model": model_api_id,
                        "prompt": full_prompt,
                        "keep_alive": "10m",
                        "stream": True,
                        "options": {"num_ctx": desired_ctx, "num_predict": max_out_tokens},
                    }
                    if image:
                        payload["images"] = [image.split(",", 1)[1] if "," in image else image]
                    req = urllib.request.Request(
                        f"{node['url']}/api/generate",
                        data=json.dumps(payload).encode("utf-8"),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with self.local_opener.open(req, timeout=180) as r:
                        for raw_line in r:
                            if self._is_aborted(run_id):
                                break
                            line = raw_line.decode("utf-8", errors="ignore").strip()
                            if not line:
                                continue
                            try:
                                chunk = json.loads(line)
                                tok = chunk.get("response") or ""
                                if tok:
                                    full_out.append(tok)
                                    gen_tokens += 1
                                    _flush_stream(False)
                            except Exception:
                                pass
        except Exception as exc:
            full_out.append(f"\n[Error: {exc}]")

        _flush_stream(True)
        elapsed = max(0.05, time.perf_counter() - t0)
        raw_joined = "".join(full_out) or "".join(reasoning_out)
        output_text = re.sub(r"<think>.*?</think>", "", raw_joined, flags=re.DOTALL).strip() or "[Empty response]"
        tok_per_sec = round(gen_tokens / elapsed, 1)

        prev = self.model_telemetry.get(node["title"], {"tok_per_sec": 0, "total_tokens": 0})
        self.model_telemetry[node["title"]] = {
            "tok_per_sec": tok_per_sec,
            "total_tokens": prev["total_tokens"] + gen_tokens,
        }

        if learn_mode and not output_text.startswith("[Error:"):
            target_brain = role or self.central_brain_name
            self.append_learned_knowledge(target_brain, base_prompt, output_text)
            lifecycle_notes.append(f"Learned & saved to brains/{target_brain}.md")

        # Pass 2: strict rule-based commit WHILE model is still warm in VRAM
        if (
            not self._is_aborted(run_id)
            and not learn_mode
            and not output_text.startswith("[Error:")
            and (read_logic_nodes or write_logic_nodes)
        ):
            spec = le.build_commit_spec(read_logic_nodes, write_logic_nodes)
            if spec:
                self._update(run_id, status_text=f"🔒 Rule Commit ({node['title']})...")
                logic_notes = run_structured_logic_commit(
                    node,
                    base_prompt,
                    output_text,
                    spec,
                    desired_ctx,
                    self.local_opener,
                )
                lifecycle_notes.extend(logic_notes)

        # Hot-unload only AFTER Pass 2 finishes
        if next_node and self.same_underlying_model(node, next_node):
            lifecycle_notes.append(f"Kept {node['title']} warm")
        elif next_node and not self.same_underlying_model(node, next_node):
            if hot_load_on:
                self.unload_model_from_vram(node)
                lifecycle_notes.append(f"Hot-unloaded {node['title']}")

        return output_text, " • ".join(lifecycle_notes), {"tok_per_sec": tok_per_sec, "tokens": gen_tokens}

    def start(self, body: Dict[str, Any]) -> Dict[str, Any]:
        raw_prompt = (body.get("prompt") or "").strip()
        chat_id = body.get("chat_id") or f"chat_{int(time.time() * 1000)}"
        image = body.get("image")
        learn_mode = bool(body.get("learn_mode", False))
        hot_load_on = bool(body.get("hot_load", self.load_settings().get("hot_load", True)))

        st = self.load_state()
        le.prepare_run_stores(st)
        plan = le.build_execution_plan(st)
        steps = plan.get("steps") or []
        toll_totals = plan.get("toll_totals") or {}
        toll_ready_init = plan.get("toll_ready_init") or {}

        run_id = f"run_{uuid.uuid4().hex[:8]}"
        init_tolls = {
            tid: {"n": int(toll_ready_init.get(tid, 0)), "q": q}
            for tid, q in toll_totals.items()
        }

        self._run_allowed_tools.clear()
        self._approval_decision = {}
        self._approval_event.clear()

        with self.cond:
            self.active_run.update({
                "run_id": run_id,
                "status": "running",
                "chat_id": chat_id,
                "prompt": raw_prompt,
                "node_status": {},
                "node_outputs": {},
                "active_edges": [],
                "toll_progress": init_tolls,
                "pending_approval": None,
                "steps_log": [],
                "swarm": [],
                "current_output": "",
                "status_text": "Starting pipeline...",
                "speed": 0.0,
                "turn_tokens": 0,
                "seq": self.active_run["seq"] + 1,
            })
            self.cond.notify_all()

        def _worker():
            step_outputs: Dict[str, str] = {}
            final_output = ""
            total_tok = 0
            last_spd = 0.0
            try:
                if not steps:
                    final_output = "No active models or wired pipeline found. Add nodes on Home."
                    self._update(run_id, current_output=final_output, status="done", status_text="Done")
                    return

                for idx, step in enumerate(steps):
                    if self._is_aborted(run_id):
                        break

                    node = step["node"]
                    nid = node["id"]
                    role = node.get("brain") or ""
                    disp = (node.get("nickname") or "").strip() or node.get("title") or "Model"
                    in_parts = [step_outputs[sid] for sid in (step.get("in_step_ids") or []) if sid in step_outputs]
                    step_in = "\n\n".join(in_parts) if in_parts else raw_prompt

                    in_edges = step.get("in_edge_ids") or []
                    if in_edges:
                        self._update(run_id, active_edges=in_edges, status_text=f"Transferring to {disp}...")
                        time.sleep(0.2)

                    swarm_entry = {
                        "routeKey": step["route_key"],
                        "label": step["label"],
                        "nodeId": nid,
                        "model": disp,
                        "brain": role or self.central_brain_name,
                        "input": step_in,
                        "output": "",
                        "stats": {},
                        "readLogicIds": step.get("read_logic_ids") or [],
                        "writeLogicIds": step.get("write_logic_ids") or [],
                    }
                    swarm_idx_box = [0]

                    def _begin(ar: Dict[str, Any]):
                        ar["active_edges"] = []
                        ar["node_status"][nid] = "working"
                        ar["steps_log"].append(f"[{step['label']} → {disp}] working...")
                        swarm_idx_box[0] = len(ar["swarm"])
                        ar["swarm"].append(swarm_entry)

                    self._mutate(_begin, run_id=run_id)

                    out, note, stats = self._run_step(
                        run_id,
                        node,
                        step_in,
                        role,
                        image if idx == 0 else None,
                        step.get("next_node"),
                        learn_mode,
                        hot_load_on,
                        step.get("read_logic_ids") or [],
                        step.get("write_logic_ids") or [],
                        swarm_idx_box[0],
                    )
                    if self._is_superseded(run_id):
                        return

                    final_output = out
                    step_outputs[step["step_id"]] = out
                    total_tok += int((stats or {}).get("tokens") or 0)
                    last_spd = float((stats or {}).get("tok_per_sec") or last_spd)
                    is_err = out.startswith("[Error:") or out.startswith("[Load Error:")

                    def _finish(ar: Dict[str, Any]):
                        ar["node_status"][nid] = "error" if is_err else "done"
                        ar["node_outputs"][nid] = out
                        ar["turn_tokens"] = total_tok
                        ar["speed"] = last_spd
                        ar["swarm"][swarm_idx_box[0]]["output"] = out
                        ar["swarm"][swarm_idx_box[0]]["stats"] = stats or {}
                        if note:
                            ar["steps_log"].append(f"⚡ {note}")
                        ar["steps_log"].append(f"→ Output ({disp}): {out[:220]}")
                        for tid in (step.get("feeds_tolls") or []):
                            if tid in ar["toll_progress"]:
                                ar["toll_progress"][tid]["n"] += 1
                        out_e = step.get("out_edge_ids") or []
                        if out_e:
                            ar["active_edges"] = out_e

                    self._mutate(_finish, run_id=run_id)
                    if step.get("out_edge_ids"):
                        time.sleep(0.18)

                if self._is_superseded(run_id):
                    return

                chat_doc = self.chat_store.load_chat(chat_id)
                if chat_doc.get("title") in ("", "New Pipeline Chat"):
                    chat_doc["title"] = raw_prompt[:32] or "Pipeline Chat"
                chat_doc["tokens"] = int(chat_doc.get("tokens") or 0) + total_tok
                snap = self.get_snapshot()
                chat_doc.setdefault("messages", []).extend([
                    {"role": "user", "text": raw_prompt},
                    {"role": "assistant", "text": final_output, "swarm": snap["swarm"], "steps_log": snap["steps_log"]},
                ])
                self.chat_store.save_chat(chat_doc)

                final_status = "stopped" if self._is_aborted(run_id) else "done"
                self._update(
                    run_id,
                    status=final_status,
                    active_edges=[],
                    pending_approval=None,
                    current_output=final_output,
                    status_text=f"{last_spd} tok/s • +{total_tok} tok" if final_status == "done" else "Stopped via Ans Now",
                )
            except Exception as exc:
                self._update(
                    run_id,
                    status="error",
                    active_edges=[],
                    pending_approval=None,
                    current_output=f"[Error: {exc}]",
                    status_text="Error",
                )

        threading.Thread(target=_worker, daemon=True).start()
        return self.get_snapshot()
