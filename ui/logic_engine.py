"""
ORDIX Logic Engine (v1.2 — Modular & Fixed)
Implements deterministic Logic Nodes:
  1. Log    — attributed Markdown memory with 2k–4k semantic rolling windows
  2. Ledger — pinned connectors & tickable checkpoints with directional IN/OUT rules
  3. Toll   — n/q synchronization barrier & crossbar patchbay forwarding Model/Log/Ledger lanes
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


ROOT_DIR = Path(__file__).resolve().parent.parent
CONTEXT_DIR = ROOT_DIR / "context"
LOGS_DIR = CONTEXT_DIR / "logs"
LEDGERS_DIR = CONTEXT_DIR / "ledgers"
PLUGINS_DIR = ROOT_DIR / "plugins"

for _d in (LOGS_DIR, LEDGERS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Atomic File Helpers & Token Estimation
# ---------------------------------------------------------------------------

def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{uuid.uuid4().hex[:6]}.tmp")
    tmp.write_text(text, encoding="utf-8")
    for i in range(6):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if i == 5:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass
                raise
            time.sleep(0.05 * (i + 1))


def _atomic_write_json(path: Path, data: Any) -> None:
    _atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False))


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, int(len(text) / 3.8))


# ---------------------------------------------------------------------------
# Semantic Block Splitter (Functions / Headings / Commits)
# ---------------------------------------------------------------------------

_CODE_BOUNDARY_RE = re.compile(
    r"(?m)^(?=(?:async\s+)?(?:def|class|function)\s+\w+|(?:export\s+)?(?:const|let|var)\s+\w+\s*=\s*(?:async\s*)?\()"
)
_HEADING_BOUNDARY_RE = re.compile(r"(?m)^(?=#{1,3}\s+)")


def _label_from_chunk(chunk: str, fallback: str) -> str:
    for line in chunk.splitlines():
        s = line.strip()
        if s and not s.startswith("```"):
            return s[:72]
    return fallback


def _subsplit_oversized(text: str, max_tokens: int) -> List[str]:
    if estimate_tokens(text) <= max_tokens:
        return [text]
    parts = [p for p in re.split(r"\n{2,}", text) if p.strip()]
    out: List[str] = []
    buf: List[str] = []
    buf_tok = 0
    for p in parts:
        pt = estimate_tokens(p)
        if buf and buf_tok + pt > max_tokens:
            out.append("\n\n".join(buf))
            buf, buf_tok = [p], pt
        else:
            buf.append(p)
            buf_tok += pt
    if buf:
        out.append("\n\n".join(buf))
    return out or [text[: max(256, max_tokens * 3)]]


def split_commit_into_blocks(
    commit: Dict[str, Any], chunk_by: str = "auto", max_tokens: int = 3000
) -> List[Dict[str, Any]]:
    content = (commit.get("content") or "").strip()
    if not content:
        return []

    raw_pieces: List[str] = [content]
    if chunk_by in ("auto", "functions"):
        if _CODE_BOUNDARY_RE.search(content):
            pieces = [p.strip() for p in _CODE_BOUNDARY_RE.split(content) if p.strip()]
            if len(pieces) > 1:
                raw_pieces = pieces
        elif chunk_by == "auto" and _HEADING_BOUNDARY_RE.search(content):
            pieces = [p.strip() for p in _HEADING_BOUNDARY_RE.split(content) if p.strip()]
            if len(pieces) > 1:
                raw_pieces = pieces

    blocks: List[Dict[str, Any]] = []
    for piece in raw_pieces:
        sub_pieces = _subsplit_oversized(piece, max_tokens)
        total_parts = len(sub_pieces)
        for idx, sp in enumerate(sub_pieces, 1):
            base_label = _label_from_chunk(sp, f"Commit {commit.get('id', '')}")
            if total_parts > 1:
                base_label = f"{base_label} [Part {idx}/{total_parts}]"
            blocks.append(
                {
                    "commit_id": commit.get("id"),
                    "model": commit.get("model", "unknown"),
                    "ts": commit.get("ts", 0),
                    "label": base_label,
                    "content": sp,
                    "tokens": estimate_tokens(sp),
                }
            )
    return blocks


# ---------------------------------------------------------------------------
# Node 1: LOG STORE
# ---------------------------------------------------------------------------

_LOG_TAG_RE = re.compile(r"<log>(.*?)</log>", re.IGNORECASE | re.DOTALL)


class LogStore:
    def __init__(self, store_id: str):
        self.store_id = re.sub(r"[^a-zA-Z0-9_-]", "_", store_id)
        self.md_path = LOGS_DIR / f"{self.store_id}.md"
        self.meta_path = LOGS_DIR / f"{self.store_id}.meta.json"

    def load_meta(self) -> Dict[str, Any]:
        if self.meta_path.exists():
            try:
                return json.loads(self.meta_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {"store_id": self.store_id, "commits": []}

    def _sync_markdown(self, meta: Dict[str, Any]) -> None:
        lines = [f"# ORDIX Log: {self.store_id}", ""]
        for c in meta.get("commits", []):
            ts_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(c["ts"]))
            lines.append(f"<!-- commit:{c['id']} | model:{c['model']} | ts:{ts_str} -->")
            lines.append(f"### [{c['id']}] {c['model']} ({ts_str})")
            lines.append(c["content"].strip())
            lines.append("")
        _atomic_write_text(self.md_path, "\n".join(lines).strip() + "\n")

    def save_meta(self, meta: Dict[str, Any]) -> None:
        _atomic_write_json(self.meta_path, meta)
        self._sync_markdown(meta)

    def clear(self) -> None:
        self.save_meta({"store_id": self.store_id, "commits": []})

    def reset_for_new_run(self, persistent: bool) -> None:
        if not persistent:
            self.clear()

    def add_commit(self, model_name: str, content: str, overwrite: bool = False) -> Optional[Dict[str, Any]]:
        clean = (content or "").strip()
        if not clean:
            return None
        meta = self.load_meta()
        commits = [] if overwrite else meta.get("commits", [])
        commit = {
            "id": f"C{len(commits) + 1}",
            "model": model_name,
            "ts": int(time.time()),
            "tokens": estimate_tokens(clean),
            "content": clean,
        }
        commits.append(commit)
        meta["commits"] = commits
        self.save_meta(meta)
        return commit

    def build_upstream_instruction(self, user_log_prompt: str) -> str:
        task = (user_log_prompt or "Record the key output and checkpoints.").strip()
        return (
            "\n\n[ORDIX LOG INSTRUCTION]\n"
            f"After completing the main request, also {task}\n"
            "Wrap ONLY the entry meant for the log inside <log>...</log> tags."
        )

    def extract_and_commit(
        self,
        model_name: str,
        raw_output: str,
        overwrite: bool = False,
        fallback_full: bool = False,
    ) -> Tuple[str, Optional[Dict[str, Any]]]:
        matches = _LOG_TAG_RE.findall(raw_output or "")
        if matches:
            entry = "\n\n".join(m.strip() for m in matches if m.strip())
            clean_output = _LOG_TAG_RE.sub("", raw_output).strip()
            commit = self.add_commit(model_name, entry, overwrite=overwrite)
            return clean_output, commit
        if fallback_full and (raw_output or "").strip():
            commit = self.add_commit(model_name, raw_output, overwrite=overwrite)
            return raw_output, commit
        return raw_output, None

    def get_blocks(self, chunk_by: str = "auto", max_tokens: int = 3000) -> List[Dict[str, Any]]:
        meta = self.load_meta()
        blocks: List[Dict[str, Any]] = []
        for c in meta.get("commits", []):
            blocks.extend(split_commit_into_blocks(c, chunk_by=chunk_by, max_tokens=max_tokens))
        for idx, b in enumerate(blocks, 1):
            b["block_num"] = idx
        return blocks

    def render_window(self, window_cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        cfg = window_cfg or {}
        mode = cfg.get("mode", "rolling_tail")
        chunk_by = cfg.get("chunk_by", "auto")
        max_tokens = max(512, min(16000, int(cfg.get("max_tokens", 3000))))
        overlap = max(0, int(cfg.get("overlap_blocks", 1)))
        include_map = bool(cfg.get("include_map", True))
        cursor = max(0, int(cfg.get("cursor_block", 0)))

        blocks = self.get_blocks(chunk_by=chunk_by, max_tokens=max_tokens)
        total = len(blocks)
        if total == 0:
            return {
                "text": "",
                "start_block": 0,
                "end_block": 0,
                "total_blocks": 0,
                "window_tokens": 0,
                "max_tokens": max_tokens,
                "next_cursor": 0,
                "blocks": [],
            }

        selected: List[Dict[str, Any]] = []
        used_tokens = 0

        if mode == "cursor_sweep":
            start = min(cursor, total - 1)
            end = start
            while end < total:
                bt = blocks[end]["tokens"]
                if selected and used_tokens + bt > max_tokens:
                    break
                selected.append(blocks[end])
                used_tokens += bt
                end += 1
            next_cursor = 0 if end >= total else max(start + 1, end - overlap)
        else:
            for b in reversed(blocks):
                if selected and used_tokens + b["tokens"] > max_tokens:
                    break
                selected.append(b)
                used_tokens += b["tokens"]
            selected.reverse()
            next_cursor = 0

        selected_nums = {b["block_num"] for b in selected}
        start_num = selected[0]["block_num"]
        end_num = selected[-1]["block_num"]

        out_lines: List[str] = []
        if include_map:
            out_lines.append(
                f"[LOG MAP: {self.store_id}.md | Window: Blocks {start_num}-{end_num} of {total} "
                f"({used_tokens}/{max_tokens} tok)]"
            )
            for b in blocks:
                marker = "►" if b["block_num"] in selected_nums else "-"
                suffix = " <-- IN WINDOW" if b["block_num"] in selected_nums else ""
                out_lines.append(f"{marker} #{b['block_num']} [{b['model']}] {b['label']}{suffix}")
            out_lines.append("")

        out_lines.append("[ACTIVE LOG WINDOW]")
        for b in selected:
            out_lines.append(f"## #{b['block_num']} ({b['model']})\n{b['content']}\n")

        return {
            "text": "\n".join(out_lines).strip(),
            "start_block": start_num,
            "end_block": end_num,
            "total_blocks": total,
            "window_tokens": used_tokens,
            "max_tokens": max_tokens,
            "next_cursor": next_cursor,
            "blocks": selected,
        }


# ---------------------------------------------------------------------------
# Node 2: LEDGER STORE
# ---------------------------------------------------------------------------

_LEDGER_ADD_RE = re.compile(r"<ledger_add>(.*?)</ledger_add>", re.IGNORECASE | re.DOTALL)
_LEDGER_TICK_RE = re.compile(r"<ledger_tick>(.*?)</ledger_tick>", re.IGNORECASE | re.DOTALL)


class LedgerStore:
    def __init__(self, store_id: str):
        self.store_id = re.sub(r"[^a-zA-Z0-9_-]", "_", store_id)
        self.json_path = LEDGERS_DIR / f"{self.store_id}.json"
        self.md_path = LEDGERS_DIR / f"{self.store_id}.md"

    def load(self) -> Dict[str, Any]:
        if self.json_path.exists():
            try:
                return json.loads(self.json_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {"store_id": self.store_id, "items": []}

    def _sync_markdown(self, data: Dict[str, Any]) -> None:
        lines = [f"# ORDIX Ledger: {self.store_id}", ""]
        for it in data.get("items", []):
            if it.get("kind") == "connector":
                lines.append(f"- 📌 **[{it['id']}]** {it['text']} *(by {it['added_by']})*")
            else:
                box = "x" if it.get("checked") else " "
                who = f" *(ticked by {it['ticked_by']})*" if it.get("ticked_by") else ""
                lines.append(f"- [{box}] **[{it['id']}]** {it['text']}{who}")
        _atomic_write_text(self.md_path, "\n".join(lines).strip() + "\n")

    def save(self, data: Dict[str, Any]) -> None:
        _atomic_write_json(self.json_path, data)
        self._sync_markdown(data)

    def clear(self) -> None:
        self.save({"store_id": self.store_id, "items": []})

    def reset_for_new_run(self, persistent_mode: str) -> None:
        if persistent_mode == "off":
            self.clear()
        elif persistent_mode == "reset_ticks":
            data = self.load()
            for it in data.get("items", []):
                if it.get("kind") != "connector":
                    it["checked"] = False
                    it["ticked_by"] = None
            self.save(data)

    def toggle_item(self, item_id: str, checked: bool, actor: str = "user") -> Dict[str, Any]:
        data = self.load()
        for it in data.get("items", []):
            if it["id"].upper() == item_id.upper():
                it["checked"] = bool(checked)
                it["ticked_by"] = actor if checked else None
                break
        self.save(data)
        return data

    def add_items(self, model_name: str, raw_lines: List[str]) -> List[Dict[str, Any]]:
        data = self.load()
        items = data.get("items", [])
        existing = {it["text"].strip().lower() for it in items}
        added: List[Dict[str, Any]] = []

        next_l = sum(1 for it in items if it["id"].startswith("L")) + 1
        next_c = sum(1 for it in items if it["id"].startswith("C")) + 1

        for line in raw_lines:
            cleaned = re.sub(r"^[\-\*\d\.\)\[\]xX\s]+", "", line).strip()
            if not cleaned:
                continue
            is_connector = cleaned.upper().startswith("PIN:") or cleaned.startswith("📌")
            if is_connector:
                cleaned = re.sub(r"^(?:PIN:|📌)\s*", "", cleaned, flags=re.IGNORECASE).strip()
            if not cleaned or cleaned.lower() in existing:
                continue

            item_id = f"C{next_c}" if is_connector else f"L{next_l}"
            if is_connector:
                next_c += 1
            else:
                next_l += 1

            item = {
                "id": item_id,
                "kind": "connector" if is_connector else "checkpoint",
                "text": cleaned,
                "checked": False,
                "added_by": model_name,
                "ticked_by": None,
                "ts": int(time.time()),
            }
            items.append(item)
            added.append(item)
            existing.add(cleaned.lower())

        data["items"] = items
        self.save(data)
        return added

    def build_upstream_add_instruction(self, custom_prompt: str = "") -> str:
        extra = f" Focus on: {custom_prompt.strip()}" if custom_prompt.strip() else ""
        return (
            "\n\n[ORDIX LEDGER WRITE INSTRUCTION]\n"
            f"List the essential connectors (prefix with 'PIN:') and verifiable checkpoints.{extra}\n"
            "Put one concise point per line inside <ledger_add>...</ledger_add> tags."
        )

    def extract_and_apply_add(self, model_name: str, raw_output: str) -> Tuple[str, List[Dict[str, Any]]]:
        matches = _LEDGER_ADD_RE.findall(raw_output or "")
        if not matches:
            return raw_output, []
        lines: List[str] = []
        for m in matches:
            lines.extend(m.splitlines())
        added = self.add_items(model_name, lines)
        clean_output = _LEDGER_ADD_RE.sub("", raw_output).strip()
        return clean_output, added

    def build_downstream_context(self) -> str:
        data = self.load()
        items = data.get("items", [])
        if not items:
            return ""
        lines = [f"[ORDIX LEDGER: {self.store_id}]"]
        for it in items:
            if it.get("kind") == "connector":
                lines.append(f"- 📌 [{it['id']}] {it['text']}")
            else:
                box = "x" if it.get("checked") else " "
                lines.append(f"- [{box}] [{it['id']}] {it['text']}")
        lines.append(
            "\nVerify your work against every connector and unchecked checkpoint above. "
            "At the end of your response, list the IDs you satisfied or verified inside "
            "<ledger_tick>L1, L2</ledger_tick> tags."
        )
        return "\n".join(lines)

    def extract_and_apply_ticks(
        self, model_name: str, raw_output: str
    ) -> Tuple[str, List[str], List[Dict[str, Any]]]:
        matches = _LEDGER_TICK_RE.findall(raw_output or "")
        ticked: List[str] = []
        data = self.load()
        if matches:
            raw_ids = re.findall(r"\bL\d+\b", " ".join(matches), flags=re.IGNORECASE)
            want = {i.upper() for i in raw_ids}
            for it in data.get("items", []):
                if it["id"].upper() in want and not it.get("checked"):
                    it["checked"] = True
                    it["ticked_by"] = model_name
                    ticked.append(it["id"])
            if ticked:
                self.save(data)
            clean_output = _LEDGER_TICK_RE.sub("", raw_output).strip()
        else:
            clean_output = raw_output

        unticked = [
            it for it in data.get("items", [])
            if it.get("kind") != "connector" and not it.get("checked")
        ]
        return clean_output, ticked, unticked


# ---------------------------------------------------------------------------
# Node Registry, Factory & Plugin Loader
# ---------------------------------------------------------------------------

BUILTIN_NODE_CATALOG: List[Dict[str, Any]] = [
    {
        "logic_type": "log",
        "title": "Log",
        "category": "Memory",
        "icon": "doc",
        "description": "Attributed Markdown log with 2k–4k semantic rolling window.",
    },
    {
        "logic_type": "ledger",
        "title": "Ledger",
        "category": "Memory",
        "icon": "checklist",
        "description": "Pinned connectors and tickable checkpoints across hops.",
    },
    {
        "logic_type": "toll",
        "title": "Toll",
        "category": "Control",
        "icon": "gate",
        "description": "Halts until all connected inputs finish (n/q), then routes to output lanes.",
    },
]


def load_plugin_nodes() -> List[Dict[str, Any]]:
    catalog = list(BUILTIN_NODE_CATALOG)
    if not PLUGINS_DIR.exists():
        return catalog
    for py_file in sorted(PLUGINS_DIR.glob("*.py")):
        if py_file.name.startswith("_"):
            continue
        try:
            spec = importlib.util.spec_from_file_location(f"ordix_plugin_{py_file.stem}", py_file)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                if hasattr(mod, "REGISTER_NODES"):
                    catalog.extend(mod.REGISTER_NODES())
        except Exception as exc:
            print(f"[ORDIX] Plugin load skipped ({py_file.name}): {exc}")
    return catalog


def create_logic_node(
    logic_type: str,
    x: int = 240,
    y: int = 160,
    clone_from: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    if clone_from:
        logic_type = clone_from.get("logic_type", logic_type)
        store_id = clone_from.get("config", {}).get("store_id") or f"{logic_type}_{uuid.uuid4().hex[:8]}"
        base_cfg = json.loads(json.dumps(clone_from.get("config", {})))
        base_cfg["store_id"] = store_id
        title = clone_from.get("nickname") or clone_from.get("title") or logic_type.title()
        return {
            "id": f"logic_{logic_type}_{uuid.uuid4().hex[:8]}",
            "kind": "logic",
            "logic_type": logic_type,
            "title": title,
            "nickname": f"{title} (Clone)",
            "engine": "LOGIC NODE",
            "is_clone": True,
            "x": x,
            "y": y,
            "config": base_cfg,
        }

    store_id = f"{logic_type}_{uuid.uuid4().hex[:8]}"
    if logic_type == "log":
        cfg: Dict[str, Any] = {
            "store_id": store_id,
            "prompt": "Record key outputs, decisions, and code checkpoints.",
            "persistent": False,
            "overwrite": False,
            "window": {
                "mode": "rolling_tail",
                "chunk_by": "auto",
                "max_tokens": 3000,
                "overlap_blocks": 1,
                "include_map": True,
                "cursor_block": 0,
            },
        }
    elif logic_type == "ledger":
        cfg = {
            "store_id": store_id,
            "prompt": "",
            "persistent": "off",
            "require_all_ticked": False,
        }
    elif logic_type == "toll":
        cfg = {"store_id": store_id, "routes": {}}
    else:
        cfg = {"store_id": store_id}

    return {
        "id": f"logic_{logic_type}_{uuid.uuid4().hex[:8]}",
        "kind": "logic",
        "logic_type": logic_type,
        "title": logic_type.title(),
        "nickname": logic_type.title(),
        "engine": "LOGIC NODE",
        "is_clone": False,
        "x": x,
        "y": y,
        "config": cfg,
    }


# ---------------------------------------------------------------------------
# Run Lifecycle & Fixed DAG Planner (Supports Model <-> Log/Ledger <-> Toll)
# ---------------------------------------------------------------------------

def prepare_run_stores(state: Dict[str, Any]) -> None:
    seen_logs = set()
    seen_ledgers = set()
    for n in state.get("nodes", []):
        if n.get("kind") != "logic":
            continue
        cfg = n.get("config") or {}
        sid = cfg.get("store_id")
        if not sid:
            continue
        ltype = n.get("logic_type")
        if ltype == "log" and sid not in seen_logs:
            seen_logs.add(sid)
            LogStore(sid).reset_for_new_run(bool(cfg.get("persistent", False)))
        elif ltype == "ledger" and sid not in seen_ledgers:
            seen_ledgers.add(sid)
            LedgerStore(sid).reset_for_new_run(str(cfg.get("persistent", "off")))


def _edge_sort_key(e: Dict[str, Any]) -> int:
    raw = str(e.get("id", ""))
    return int(raw) if raw.isdigit() else 999999


def _append_unique(lst: List[str], val: str) -> None:
    if val not in lst:
        lst.append(val)


def build_execution_plan(state: Dict[str, Any]) -> Dict[str, Any]:
    nodes = state.get("nodes") or []
    edges = sorted(state.get("edges") or [], key=_edge_sort_key)
    by_id = {n["id"]: n for n in nodes}
    model_nodes = [n for n in nodes if n.get("kind") != "logic"]

    if not edges:
        if not model_nodes:
            return {"mode": "empty", "steps": [], "toll_totals": {}, "toll_ready_init": {}}
        first = next((n for n in model_nodes if n.get("live") is not False), model_nodes[0])
        return {
            "mode": "single",
            "steps": [{
                "step_id": "step_1",
                "route_key": "node_1",
                "label": "Route 1 (Direct)",
                "node": first,
                "in_step_ids": [],
                "in_edge_ids": [],
                "out_edge_ids": [],
                "read_logic_ids": [],
                "write_logic_ids": [],
                "feeds_tolls": [],
                "next_node": None,
            }],
            "toll_totals": {},
            "toll_ready_init": {},
        }

    wired_ids = {e["from"] for e in edges} | {e["to"] for e in edges}
    has_logic = any((by_id.get(nid) or {}).get("kind") == "logic" for nid in wired_ids)

    if not has_logic:
        steps: List[Dict[str, Any]] = []
        first_node = by_id.get(edges[0]["from"])
        if first_node:
            steps.append({
                "step_id": "step_0",
                "route_key": "start",
                "label": "Start (Pass 1)",
                "node": first_node,
                "in_step_ids": [],
                "in_edge_ids": [],
                "out_edge_ids": [],
                "read_logic_ids": [],
                "write_logic_ids": [],
                "feeds_tolls": [],
                "next_node": None,
            })
        for idx, edge in enumerate(edges, 1):
            target = by_id.get(edge["to"])
            if not target:
                continue
            wid = str(edge.get("id", idx))
            loop_tag = " ↻ SELF-LOOP" if edge["from"] == edge["to"] else ""
            prev_id = steps[-1]["step_id"] if steps else None
            steps.append({
                "step_id": f"step_{idx}",
                "route_key": f"wire_{wid}",
                "label": f"Path ({wid}){loop_tag}",
                "node": target,
                "in_step_ids": [prev_id] if prev_id else [],
                "in_edge_ids": [wid],
                "out_edge_ids": [],
                "read_logic_ids": [],
                "write_logic_ids": [],
                "feeds_tolls": [],
                "next_node": None,
            })
        for i in range(len(steps) - 1):
            steps[i]["next_node"] = steps[i + 1]["node"]
        return {"mode": "linear", "steps": steps, "toll_totals": {}, "toll_ready_init": {}}

    first_seen_order: Dict[str, int] = {}
    for idx, e in enumerate(edges):
        for nid in (e["from"], e["to"]):
            if nid not in first_seen_order:
                first_seen_order[nid] = idx

    wired_models = [
        nid for nid in sorted(wired_ids, key=lambda x: first_seen_order.get(x, 999999))
        if (by_id.get(nid) or {}).get("kind") != "logic" and nid in by_id
    ]
    if not wired_models:
        return {"mode": "empty", "steps": [], "toll_totals": {}, "toll_ready_init": {}}

    write_logic: Dict[str, List[str]] = {m: [] for m in wired_models}
    read_logic: Dict[str, List[str]] = {m: [] for m in wired_models}
    direct_in: Dict[str, List[str]] = {m: [] for m in wired_models}
    direct_edges: Dict[Tuple[str, str], List[str]] = {}
    deps: Dict[str, set] = {m: set() for m in wired_models}
    self_loops: Dict[str, List[str]] = {m: [] for m in wired_models}

    logic_writers: Dict[str, List[str]] = {}
    logic_readers: Dict[str, List[str]] = {}
    # Toll accepts BOTH model nodes AND store logic nodes (Log/Ledger) on IN and OUT
    toll_in: Dict[str, List[str]] = {}
    toll_out: Dict[str, List[str]] = {}
    toll_in_edges: Dict[Tuple[str, str], List[str]] = {}
    toll_out_edges: Dict[Tuple[str, str], List[str]] = {}

    def _is_logic(n: Dict[str, Any]) -> bool:
        return n.get("kind") == "logic"

    def _is_toll(n: Dict[str, Any]) -> bool:
        return _is_logic(n) and n.get("logic_type") == "toll"

    def _is_store(n: Dict[str, Any]) -> bool:
        return _is_logic(n) and n.get("logic_type") in ("log", "ledger")

    for e in edges:
        u, v = e["from"], e["to"]
        eid = str(e.get("id", ""))
        nu, nv = by_id.get(u), by_id.get(v)
        if not nu or not nv:
            continue

        if _is_toll(nv) and not _is_toll(nu):
            # Model -> Toll OR Log/Ledger -> Toll
            _append_unique(toll_in.setdefault(v, []), u)
            toll_in_edges.setdefault((u, v), []).append(eid)
        elif _is_toll(nu) and not _is_toll(nv):
            # Toll -> Model OR Toll -> Log/Ledger
            _append_unique(toll_out.setdefault(u, []), v)
            toll_out_edges.setdefault((u, v), []).append(eid)
        elif not _is_logic(nu) and _is_store(nv):
            # Model -> Log/Ledger
            _append_unique(write_logic[u], v)
            _append_unique(logic_writers.setdefault(v, []), u)
            direct_edges.setdefault((u, v), []).append(eid)
        elif _is_store(nu) and not _is_logic(nv):
            # Log/Ledger -> Model
            _append_unique(read_logic[v], u)
            _append_unique(logic_readers.setdefault(u, []), v)
            direct_edges.setdefault((u, v), []).append(eid)
        elif not _is_logic(nu) and not _is_logic(nv):
            if u == v:
                self_loops[u].append(eid)
            else:
                _append_unique(direct_in[v], u)
                deps[v].add(u)
                direct_edges.setdefault((u, v), []).append(eid)

    # Resolve Toll -> Log/Ledger (routes model inputs into a downstream Log/Ledger store)
    for tid, outs in toll_out.items():
        t_node = by_id.get(tid) or {}
        routes = (t_node.get("config") or {}).get("routes") or {}
        has_custom = any(isinstance(v, list) and len(v) > 0 for v in routes.values())
        for out_id in outs:
            out_node = by_id.get(out_id)
            if not out_node or not _is_store(out_node):
                continue
            for src in toll_in.get(tid, []):
                src_node = by_id.get(src)
                if not src_node or _is_logic(src_node):
                    continue
                if not has_custom or out_id in (routes.get(src) or []):
                    _append_unique(write_logic[src], out_id)
                    _append_unique(logic_writers.setdefault(out_id, []), src)

    # Direct Log/Ledger reader dependencies
    for lid, writers in logic_writers.items():
        for r in logic_readers.get(lid, []):
            for w in writers:
                if w != r:
                    deps[r].add(w)

    # Toll barrier dependencies (Model inputs AND writers of Log/Ledger inputs)
    toll_gates_for_model: Dict[str, List[str]] = {m: [] for m in wired_models}
    for tid, srcs in toll_in.items():
        # Collect every upstream model that must finish before this Toll opens
        barrier_models: List[str] = []
        for src in srcs:
            src_node = by_id.get(src)
            if not src_node:
                continue
            if not _is_logic(src_node):
                _append_unique(barrier_models, src)
            elif _is_store(src_node):
                for w in logic_writers.get(src, []):
                    _append_unique(barrier_models, w)

        for out_id in toll_out.get(tid, []):
            out_node = by_id.get(out_id)
            if not out_node:
                continue
            if not _is_logic(out_node):
                _append_unique(toll_gates_for_model[out_id], tid)
                for bm in barrier_models:
                    if bm != out_id:
                        deps[out_id].add(bm)
            elif _is_store(out_node):
                for r in logic_readers.get(out_id, []):
                    for bm in barrier_models:
                        if bm != r:
                            deps[r].add(bm)

    # Kahn topological sort with canvas-wiring tie-breaker
    in_deg = {m: len(deps[m]) for m in wired_models}
    adj: Dict[str, List[str]] = {m: [] for m in wired_models}
    for m, dset in deps.items():
        for d in dset:
            adj[d].append(m)

    ordered: List[str] = []
    ready = sorted([m for m in wired_models if in_deg[m] == 0], key=lambda x: first_seen_order[x])
    while ready:
        cur = ready.pop(0)
        ordered.append(cur)
        for nxt in adj[cur]:
            in_deg[nxt] -= 1
            if in_deg[nxt] == 0:
                ready.append(nxt)
        ready.sort(key=lambda x: first_seen_order[x])

    for m in wired_models:
        if m not in ordered:
            ordered.append(m)

    order_pos = {m: i for i, m in enumerate(ordered)}

    # Map which model's completion satisfies each Toll input lane (for accurate n/q progress)
    toll_feeds_by_model: Dict[str, List[str]] = {m: [] for m in wired_models}
    toll_extra_out_edges: Dict[str, List[str]] = {m: [] for m in wired_models}
    toll_ready_init: Dict[str, int] = {}

    for tid, srcs in toll_in.items():
        ready_now = 0
        for src in srcs:
            src_node = by_id.get(src)
            if not src_node:
                continue
            if not _is_logic(src_node):
                toll_feeds_by_model[src].append(tid)
                toll_extra_out_edges[src].extend(toll_in_edges.get((src, tid), []))
            elif _is_store(src_node):
                writers = [w for w in logic_writers.get(src, []) if w in order_pos]
                if writers:
                    # Last writer in topo order completes this Log/Ledger lane into Toll
                    last_w = max(writers, key=lambda w: order_pos[w])
                    toll_feeds_by_model[last_w].append(tid)
                    toll_extra_out_edges[last_w].extend(toll_in_edges.get((src, tid), []))
                else:
                    # Persistent/pre-filled Log/Ledger with no writers is already ready
                    ready_now += 1
        if ready_now:
            toll_ready_init[tid] = ready_now

    steps = []
    final_step_for_model: Dict[str, str] = {}
    step_num = 0

    for mid in ordered:
        step_num += 1
        sid = f"step_{step_num}"
        in_steps: List[str] = []
        in_edge_ids: List[str] = []
        step_read_logic = list(read_logic[mid])

        for p in direct_in[mid]:
            if p in final_step_for_model:
                _append_unique(in_steps, final_step_for_model[p])
                in_edge_ids.extend(direct_edges.get((p, mid), []))

        # Forward BOTH model outputs AND Log/Ledger stores routed through Toll gates!
        for tid in toll_gates_for_model[mid]:
            t_node = by_id.get(tid) or {}
            routes = (t_node.get("config") or {}).get("routes") or {}
            has_custom = any(isinstance(v, list) and len(v) > 0 for v in routes.values())
            for src in toll_in.get(tid, []):
                if has_custom and mid not in (routes.get(src) or []):
                    continue
                src_node = by_id.get(src)
                if not src_node:
                    continue
                if not _is_logic(src_node):
                    if src in final_step_for_model:
                        _append_unique(in_steps, final_step_for_model[src])
                elif _is_store(src_node):
                    _append_unique(step_read_logic, src)
            in_edge_ids.extend(toll_out_edges.get((tid, mid), []))

        for lid in step_read_logic:
            in_edge_ids.extend(direct_edges.get((lid, mid), []))

        out_edge_ids: List[str] = []
        for lid in write_logic[mid]:
            out_edge_ids.extend(direct_edges.get((mid, lid), []))
        out_edge_ids.extend(toll_extra_out_edges[mid])

        has_loops = bool(self_loops[mid])
        node = by_id[mid]
        steps.append({
            "step_id": sid,
            "route_key": f"dag_{mid}",
            "label": (
                f"Step {step_num}"
                + (" (Toll Gate)" if toll_gates_for_model[mid]
                   else (" (Fan-In)" if len(in_steps) + len(step_read_logic) > 1 else ""))
            ),
            "node": node,
            "in_step_ids": in_steps,
            "in_edge_ids": list(dict.fromkeys(in_edge_ids)),
            "out_edge_ids": [] if has_loops else list(dict.fromkeys(out_edge_ids)),
            "read_logic_ids": step_read_logic,
            "write_logic_ids": write_logic[mid],
            "feeds_tolls": [] if has_loops else toll_feeds_by_model[mid],
            "next_node": None,
        })
        final_step_for_model[mid] = sid

        for loop_idx, wid in enumerate(self_loops[mid], 1):
            is_last_loop = loop_idx == len(self_loops[mid])
            step_num += 1
            lsid = f"step_{step_num}"
            steps.append({
                "step_id": lsid,
                "route_key": f"wire_{wid or loop_idx}",
                "label": f"Step {step_num} ↻ LOOP",
                "node": node,
                "in_step_ids": [final_step_for_model[mid]],
                "in_edge_ids": [wid] if wid else [],
                "out_edge_ids": list(dict.fromkeys(out_edge_ids)) if is_last_loop else [],
                "read_logic_ids": step_read_logic,
                "write_logic_ids": write_logic[mid],
                "feeds_tolls": toll_feeds_by_model[mid] if is_last_loop else [],
                "next_node": None,
            })
            final_step_for_model[mid] = lsid

    for i in range(len(steps) - 1):
        steps[i]["next_node"] = steps[i + 1]["node"]

    toll_totals = {tid: len(srcs) for tid, srcs in toll_in.items()}
    return {
        "mode": "dag",
        "steps": steps,
        "toll_totals": toll_totals,
        "toll_ready_init": toll_ready_init,
    }


def apply_step_logic_pre(
    prompt: str,
    read_logic_nodes: List[Dict[str, Any]],
    write_logic_nodes: List[Dict[str, Any]],
    strict_mode: bool = False,
) -> Tuple[str, bool]:
    sections: List[str] = [prompt.strip()]
    state_mutated = False

    for ln in read_logic_nodes:
        cfg = ln.get("config") or {}
        sid = cfg.get("store_id")
        if not sid:
            continue
        ltype = ln.get("logic_type")
        if ltype == "log":
            win_cfg = cfg.setdefault("window", {})
            rendered = LogStore(sid).render_window(win_cfg)
            if rendered["text"]:
                sections.append(rendered["text"])
            if win_cfg.get("mode") == "cursor_sweep" and rendered["total_blocks"] > 0:
                win_cfg["cursor_block"] = rendered["next_cursor"]
                state_mutated = True
        elif ltype == "ledger":
            if strict_mode:
                items = LedgerStore(sid).load().get("items", [])
                if items:
                    lines = [f"[ORDIX LEDGER: {sid}]"]
                    for it in items:
                        if it.get("kind") == "connector":
                            lines.append(f"- PIN [{it['id']}] {it['text']}")
                        else:
                            box = "x" if it.get("checked") else " "
                            lines.append(f"- [{box}] [{it['id']}] {it['text']}")
                    sections.append("\n".join(lines))
            else:
                ctx = LedgerStore(sid).build_downstream_context()
                if ctx:
                    sections.append(ctx)

    augmented = "\n\n".join(s for s in sections if s)

    if not strict_mode:
        for ln in write_logic_nodes:
            cfg = ln.get("config") or {}
            ltype = ln.get("logic_type")
            if ltype == "log":
                augmented += LogStore(cfg.get("store_id", "log")).build_upstream_instruction(cfg.get("prompt", ""))
            elif ltype == "ledger":
                augmented += LedgerStore(cfg.get("store_id", "ledger")).build_upstream_add_instruction(cfg.get("prompt", ""))

    return augmented, state_mutated


# ---------------------------------------------------------------------------
# Strict Rule-Based Commit Layer (Tools / JSON Schema / Non-Empty GBNF)
# ---------------------------------------------------------------------------

def build_commit_spec(
    read_logic_nodes: List[Dict[str, Any]],
    write_logic_nodes: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    props: Dict[str, Any] = {}
    required: List[str] = []
    bindings: List[Dict[str, Any]] = []
    instructions: List[str] = [
        "Extract ONLY the structured JSON state updates for the assistant output above."
    ]

    log_idx = led_w_idx = led_r_idx = 0

    for ln in write_logic_nodes:
        cfg = ln.get("config") or {}
        sid = cfg.get("store_id")
        if not sid:
            continue
        name = ln.get("nickname") or ln.get("title") or sid
        ltype = ln.get("logic_type")

        if ltype == "log":
            log_idx += 1
            key = f"log_{log_idx}"
            task = (cfg.get("prompt") or "Record key outputs, decisions, and exact constants.").strip()
            props[key] = {"type": "string", "minLength": 1}
            required.append(key)
            bindings.append({
                "op": "log_write",
                "key": key,
                "store_id": sid,
                "name": name,
                "overwrite": bool(cfg.get("overwrite", False)),
            })
            instructions.append(f"- {key}: non-empty concise log entry for '{name}'. Task: {task}")

        elif ltype == "ledger":
            led_w_idx += 1
            p_key, c_key = f"pins_{led_w_idx}", f"checks_{led_w_idx}"
            focus = (cfg.get("prompt") or "").strip()
            extra = f" Focus on: {focus}" if focus else ""
            props[p_key] = {"type": "array", "items": {"type": "string"}}
            props[c_key] = {"type": "array", "items": {"type": "string"}}
            required.extend([p_key, c_key])
            bindings.append({
                "op": "ledger_write",
                "pins_key": p_key,
                "checks_key": c_key,
                "store_id": sid,
                "name": name,
            })
            instructions.append(f"- {p_key}: sticky invariant rules/constraints for '{name}'.{extra}")
            instructions.append(f"- {c_key}: concise verifiable checkpoints for '{name}'.{extra}")

    for ln in read_logic_nodes:
        cfg = ln.get("config") or {}
        sid = cfg.get("store_id")
        if not sid or ln.get("logic_type") != "ledger":
            continue
        name = ln.get("nickname") or ln.get("title") or sid
        items = LedgerStore(sid).load().get("items", [])
        pending = [it for it in items if it.get("kind") != "connector" and not it.get("checked")]
        if not pending:
            continue
        led_r_idx += 1
        t_key = f"tick_{led_r_idx}"
        allowed_ids = [it["id"] for it in pending]
        props[t_key] = {"type": "array", "items": {"type": "string", "enum": allowed_ids}}
        required.append(t_key)
        bindings.append({
            "op": "ledger_tick",
            "key": t_key,
            "store_id": sid,
            "name": name,
            "allowed_ids": allowed_ids,
        })
        cp_list = "; ".join(f"{it['id']}={it['text']}" for it in pending)
        instructions.append(
            f"- {t_key}: list ONLY the checkpoint IDs clearly satisfied above ({cp_list}). Leave [] if none."
        )

    if not bindings:
        return None

    schema = {
        "type": "object",
        "properties": props,
        "required": required,
        "additionalProperties": False,
    }
    return {
        "schema": schema,
        "gbnf": build_commit_gbnf(schema),
        "bindings": bindings,
        "instruction": "\n".join(instructions),
    }


def build_commit_gbnf(schema: Dict[str, Any]) -> str:
    props = schema.get("properties") or {}
    lines = [
        r'ws ::= [ \t\n\r]*',
        r'char ::= [^"\\\x7F\x00-\x1F] | "\\" (["\\/bfnrt] | "u" [0-9a-fA-F]{4})',
        r'jstr ::= "\"" char* "\""',
        r'jstrne ::= "\"" char+ "\""',
    ]
    field_rules: List[str] = []

    for idx, (key, prop) in enumerate(props.items()):
        rname = f"val_{idx}"
        if prop.get("type") == "string":
            lines.append(f"{rname} ::= {'jstrne' if prop.get('minLength', 0) >= 1 else 'jstr'}")
        else:
            enum_vals = (prop.get("items") or {}).get("enum")
            if enum_vals:
                ename = f"enum_{idx}"
                choices = " | ".join(json.dumps(f'"{v}"') for v in enum_vals)
                lines.append(f"{ename} ::= {choices}")
                lines.append(f'{rname} ::= "[" ws ( {ename} ( ws "," ws {ename} )* )? ws "]"')
            else:
                lines.append(f'{rname} ::= "[" ws ( jstr ( ws "," ws jstr )* )? ws "]"')
        field_rules.append(f'{json.dumps(chr(34) + key + chr(34))} ws ":" ws {rname}')

    body = ' ws "," ws '.join(field_rules)
    lines.insert(0, f'root ::= "{{" ws {body} ws "}}"')
    return "\n".join(lines)


def validate_commit_payload(
    payload: Any,
    spec: Dict[str, Any],
    require_nonempty_logs: bool = True,
) -> bool:
    if not isinstance(payload, dict):
        return False
    for b in spec.get("bindings", []):
        op = b["op"]
        if op == "log_write":
            val = payload.get(b["key"])
            if not isinstance(val, str):
                return False
            if require_nonempty_logs and not val.strip():
                return False
        elif op == "ledger_write":
            if not isinstance(payload.get(b["pins_key"]), list):
                return False
            if not isinstance(payload.get(b["checks_key"]), list):
                return False
        elif op == "ledger_tick":
            vals = payload.get(b["key"])
            if not isinstance(vals, list):
                return False
            allowed = {x.upper() for x in b["allowed_ids"]}
            if any(not isinstance(v, str) or v.upper() not in allowed for v in vals):
                return False
    return True


def apply_structured_commit(
    model_label: str,
    payload: Dict[str, Any],
    spec: Dict[str, Any],
) -> List[str]:
    notes: List[str] = []
    for b in spec.get("bindings", []):
        op = b["op"]
        sid = b["store_id"]
        name = b["name"]

        if op == "log_write":
            entry = (payload.get(b["key"]) or "").strip()
            if entry:
                commit = LogStore(sid).add_commit(
                    model_label, entry, overwrite=bool(b.get("overwrite", False))
                )
                if commit:
                    notes.append(f"Log '{name}': +{commit['id']} by {model_label} ({commit['tokens']}t)")

        elif op == "ledger_write":
            lines: List[str] = []
            for p in (payload.get(b["pins_key"]) or []):
                if isinstance(p, str) and p.strip():
                    clean_p = re.sub(r"^(?:PIN:|📌)\s*", "", p.strip(), flags=re.IGNORECASE)
                    if clean_p:
                        lines.append(f"PIN: {clean_p}")
            for c in (payload.get(b["checks_key"]) or []):
                if isinstance(c, str) and c.strip():
                    lines.append(c.strip())
            if lines:
                added = LedgerStore(sid).add_items(model_label, lines)
                if added:
                    notes.append(f"Ledger '{name}': +{len(added)} rule(s) by {model_label}")

        elif op == "ledger_tick":
            want = {v.upper() for v in (payload.get(b["key"]) or []) if isinstance(v, str)}
            if want:
                store = LedgerStore(sid)
                data = store.load()
                ticked: List[str] = []
                for it in data.get("items", []):
                    if it.get("kind") != "connector" and not it.get("checked") and it["id"].upper() in want:
                        it["checked"] = True
                        it["ticked_by"] = model_label
                        ticked.append(it["id"])
                if ticked:
                    store.save(data)
                    unticked_left = sum(
                        1 for it in data.get("items", [])
                        if it.get("kind") != "connector" and not it.get("checked")
                    )
                    notes.append(f"Ledger '{name}': ticked {', '.join(ticked)} ({unticked_left} left)")
    return notes
