"""
ORDIX Logic Engine (v1.1)
Implements deterministic Logic Nodes:
  1. Log    — attributed Markdown memory with 2k–4k semantic rolling windows
  2. Ledger — pinned connectors & tickable checkpoints with directional IN/OUT rules
Plus a plugin loader hook so future nodes (Toll, Supra Cluster) drop in cleanly.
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
    os.replace(tmp, path)


def _atomic_write_json(path: Path, data: Any) -> None:
    _atomic_write_text(path, json.dumps(data, indent=2, ensure_ascii=False))


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    # ~3.8 chars/token balances prose and code without external tokenizers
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
    """Sub-split a single giant block on blank lines so it never breaks the window cap."""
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
# Node 1: LOG STORE (Attributed Markdown + Rolling 2k–4k Window)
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
        """Rule 1: Append log instruction to the end of the upstream node's prompt."""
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
        """Build a 2k–4k token rolling window + compact Block Map for downstream nodes & UI."""
        cfg = window_cfg or {}
        mode = cfg.get("mode", "rolling_tail")          # "rolling_tail" | "cursor_sweep"
        chunk_by = cfg.get("chunk_by", "auto")          # "auto" | "commits" | "functions"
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
            # rolling_tail: newest whole blocks that fit inside max_tokens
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
# Node 2: LEDGER STORE (Connectors + Tickable Checkpoints)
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
        """persistent_mode: 'off' | 'reset_ticks' | 'keep_all'"""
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
        """Rule 1 (wire pointing IN): tell upstream model to extract key points."""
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
        """Rule 2 (wire pointing OUT): inject connectors & checkpoints + tick instruction."""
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
# Node Registry, Factory & Plugin Loader (Core + Future Toll / Supra)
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
]


def load_plugin_nodes() -> List[Dict[str, Any]]:
    """Auto-discover paid/external node plugins from plugins/*.py without core flags."""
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
    """Rule 3: Clones share store_id (.md/.json); fresh nodes allocate a new store_id."""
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
            "persistent": "off",  # "off" | "reset_ticks" | "keep_all"
            "require_all_ticked": False,
        }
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
# Run Lifecycle, DAG Planner (Rule 4 Fan-In) & Pre/Post Step Hooks
# ---------------------------------------------------------------------------

def prepare_run_stores(state: Dict[str, Any]) -> None:
    """Reset non-persistent Logs and off/reset_ticks Ledgers at the start of a run."""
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


def build_execution_plan(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Produces an ordered list of model execution steps.
    - Pure model pipelines keep exact v1.0 wire order (including multi-pass self-loops).
    - Pipelines containing Log/Ledger nodes run in topological DAG order so fan-in
      (e.g., Bonsai -> Qwen AND Bonsai -> Log -> Qwen) executes Qwen ONCE with both inputs.
    """
    nodes = state.get("nodes") or []
    edges = sorted(state.get("edges") or [], key=_edge_sort_key)
    by_id = {n["id"]: n for n in nodes}
    model_nodes = [n for n in nodes if n.get("kind") != "logic"]

    if not edges:
        if not model_nodes:
            return {"mode": "empty", "steps": []}
        first = next((n for n in model_nodes if n.get("live") is not False), model_nodes[0])
        return {
            "mode": "single",
            "steps": [{
                "step_id": "step_1",
                "route_key": "node_1",
                "label": "Route 1 (Direct)",
                "node": first,
                "in_step_ids": [],
                "read_logic_ids": [],
                "write_logic_ids": [],
                "next_node": None,
            }],
        }

    wired_ids = {e["from"] for e in edges} | {e["to"] for e in edges}
    has_logic = any((by_id.get(nid) or {}).get("kind") == "logic" for nid in wired_ids)

    # Exact v1.0 linear/self-loop behavior when no Logic Nodes are wired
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
                "read_logic_ids": [],
                "write_logic_ids": [],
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
                "read_logic_ids": [],
                "write_logic_ids": [],
                "next_node": None,
            })
        for i in range(len(steps) - 1):
            steps[i]["next_node"] = steps[i + 1]["node"]
        return {"mode": "linear", "steps": steps}

    # DAG Fan-In mode with Logic Nodes (Log / Ledger)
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
        return {"mode": "empty", "steps": []}

    write_logic: Dict[str, List[str]] = {m: [] for m in wired_models}
    read_logic: Dict[str, List[str]] = {m: [] for m in wired_models}
    direct_in: Dict[str, List[str]] = {m: [] for m in wired_models}
    deps: Dict[str, set] = {m: set() for m in wired_models}
    self_loops: Dict[str, List[str]] = {m: [] for m in wired_models}

    logic_writers: Dict[str, List[str]] = {}
    logic_readers: Dict[str, List[str]] = {}

    for e in edges:
        u, v = e["from"], e["to"]
        nu, nv = by_id.get(u), by_id.get(v)
        if not nu or not nv:
            continue
        u_logic = nu.get("kind") == "logic"
        v_logic = nv.get("kind") == "logic"

        if not u_logic and v_logic:
            if v not in write_logic[u]:
                write_logic[u].append(v)
            logic_writers.setdefault(v, []).append(u)
        elif u_logic and not v_logic:
            if u not in read_logic[v]:
                read_logic[v].append(u)
            logic_readers.setdefault(u, []).append(v)
        elif not u_logic and not v_logic:
            if u == v:
                self_loops[u].append(str(e.get("id", "")))
            else:
                if u not in direct_in[v]:
                    direct_in[v].append(u)
                deps[v].add(u)

    # Transitive ordering: any writer of Logic L must complete before any reader of L starts
    for lid, writers in logic_writers.items():
        for r in logic_readers.get(lid, []):
            for w in writers:
                if w != r:
                    deps[r].add(w)

    # Kahn topological sort (tie-broken by canvas wire order)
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

    # Break any remaining cycle cleanly by wire order
    for m in wired_models:
        if m not in ordered:
            ordered.append(m)

    steps = []
    final_step_for_model: Dict[str, str] = {}
    step_num = 0

    for mid in ordered:
        step_num += 1
        sid = f"step_{step_num}"
        in_steps = [final_step_for_model[p] for p in direct_in[mid] if p in final_step_for_model]
        node = by_id[mid]
        steps.append({
            "step_id": sid,
            "route_key": f"dag_{mid}",
            "label": f"Step {step_num}" + (" (Fan-In)" if len(in_steps) + len(read_logic[mid]) > 1 else ""),
            "node": node,
            "in_step_ids": in_steps,
            "read_logic_ids": read_logic[mid],
            "write_logic_ids": write_logic[mid],
            "next_node": None,
        })
        final_step_for_model[mid] = sid

        for loop_idx, wid in enumerate(self_loops[mid], 1):
            step_num += 1
            lsid = f"step_{step_num}"
            steps.append({
                "step_id": lsid,
                "route_key": f"wire_{wid or loop_idx}",
                "label": f"Step {step_num} ↻ LOOP",
                "node": node,
                "in_step_ids": [final_step_for_model[mid]],
                "read_logic_ids": read_logic[mid],
                "write_logic_ids": write_logic[mid],
                "next_node": None,
            })
            final_step_for_model[mid] = lsid

    for i in range(len(steps) - 1):
        steps[i]["next_node"] = steps[i + 1]["node"]
    return {"mode": "dag", "steps": steps}


def apply_step_logic_pre(
    prompt: str,
    read_logic_nodes: List[Dict[str, Any]],
    write_logic_nodes: List[Dict[str, Any]],
) -> Tuple[str, bool]:
    """
    Rule 1 & Rule 4:
    - Injects incoming Log rolling windows (2k-4k) + Ledger checklists alongside upstream output.
    - Appends outgoing Log/Ledger write instructions at the end of the prompt.
    Returns (augmented_prompt, state_mutated).
    """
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
            ctx = LedgerStore(sid).build_downstream_context()
            if ctx:
                sections.append(ctx)

    augmented = "\n\n".join(s for s in sections if s)

    for ln in write_logic_nodes:
        cfg = ln.get("config") or {}
        ltype = ln.get("logic_type")
        if ltype == "log":
            augmented += LogStore(cfg.get("store_id", "log")).build_upstream_instruction(cfg.get("prompt", ""))
        elif ltype == "ledger":
            augmented += LedgerStore(cfg.get("store_id", "ledger")).build_upstream_add_instruction(cfg.get("prompt", ""))

    return augmented, state_mutated


def apply_step_logic_post(
    model_label: str,
    raw_output: str,
    read_logic_nodes: List[Dict[str, Any]],
    write_logic_nodes: List[Dict[str, Any]],
) -> Tuple[str, List[str]]:
    """Extracts <log>, <ledger_add>, and <ledger_tick> tags, commits them, and strips tags."""
    clean = raw_output or ""
    notes: List[str] = []

    for ln in write_logic_nodes:
        cfg = ln.get("config") or {}
        sid = cfg.get("store_id")
        if not sid:
            continue
        name = ln.get("nickname") or ln.get("title") or sid
        ltype = ln.get("logic_type")
        if ltype == "log":
            clean, commit = LogStore(sid).extract_and_commit(
                model_label, clean, overwrite=bool(cfg.get("overwrite", False))
            )
            if commit:
                notes.append(f"📝 Log '{name}': +{commit['id']} by {model_label} ({commit['tokens']}t)")
        elif ltype == "ledger":
            clean, added = LedgerStore(sid).extract_and_apply_add(model_label, clean)
            if added:
                notes.append(f"📋 Ledger '{name}': +{len(added)} point(s) by {model_label}")

    for ln in read_logic_nodes:
        cfg = ln.get("config") or {}
        sid = cfg.get("store_id")
        if not sid or ln.get("logic_type") != "ledger":
            continue
        name = ln.get("nickname") or ln.get("title") or sid
        clean, ticked, unticked = LedgerStore(sid).extract_and_apply_ticks(model_label, clean)
        if ticked:
            notes.append(f"☑ Ledger '{name}': ticked {', '.join(ticked)} ({len(unticked)} left)")

    return clean.strip() or raw_output, notes
                                
