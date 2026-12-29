"""
ORDIX Paths, Atomic Storage, Settings, Pipeline State, Brains & Layouts (v1.3)
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.parse
import uuid
import webbrowser
from typing import Any, Callable, Dict, List, Optional, Tuple

PORT = 8765
MANAGED_LLAMA_PORT = 8082

UI_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(UI_DIR, "static")
BASE_DIR = os.path.dirname(UI_DIR)

STATE_FILE = os.path.join(BASE_DIR, "ordix_pipeline.json")
SETTINGS_FILE = os.path.join(BASE_DIR, "ordix_settings.json")
LLAMA_LOG_FILE = os.path.join(BASE_DIR, "llama_server.log")
CRASH_LOG_FILE = os.path.join(BASE_DIR, "ordix_crash.log")

BRAINS_DIR = os.path.join(BASE_DIR, "brains")
MODELS_DIR = os.path.join(BASE_DIR, "models")
CHATS_DIR = os.path.join(BASE_DIR, "chats")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
LAYOUTS_DIR = os.path.join(BASE_DIR, "layouts")

for _d in (STATIC_DIR, CHATS_DIR, BRAINS_DIR, MODELS_DIR, OUTPUTS_DIR, LAYOUTS_DIR):
    os.makedirs(_d, exist_ok=True)

CENTRAL_BRAIN_NAME = "ORDIX"
CENTRAL_BRAIN_DEFAULT = (
    "# ORDIX Central Brain\n\n"
    "Core orchestration memory and global system directives for all pipelines.\n"
)

STATE_LOCK = threading.Lock()
SETTINGS_LOCK = threading.Lock()

_MEM_STATE: Optional[Dict[str, Any]] = None
_MEM_SETTINGS: Optional[Dict[str, Any]] = None


# ---------------------------------------------------------------------------
# Atomic File I/O
# ---------------------------------------------------------------------------

def _replace_with_retry(tmp: str, path: str, retries: int = 6) -> None:
    for i in range(retries):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            if i == retries - 1:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
                raise
            time.sleep(0.05 * (i + 1))


def write_json_atomic(path: str, data: Any) -> None:
    tmp = f"{path}.{uuid.uuid4().hex[:6]}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    _replace_with_retry(tmp, path)


def write_text_atomic(path: str, text: str) -> None:
    tmp = f"{path}.{uuid.uuid4().hex[:6]}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    _replace_with_retry(tmp, path)


def resolve_download_dir(target: str) -> str:
    if target == "usb":
        return OUTPUTS_DIR
    home = os.path.expanduser("~")
    od_dl = os.path.join(home, "OneDrive", "Downloads")
    std_dl = os.path.join(home, "Downloads")
    return od_dl if (os.path.isdir(od_dl) and not os.path.isdir(std_dl)) else std_dl


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

def default_settings() -> Dict[str, Any]:
    return {
        "provider_ports": {
            "llama.cpp": [MANAGED_LLAMA_PORT, 8080],
            "Ollama": [11434],
            "LM Studio": [1234],
            "Custom OpenAI": [8000, 5000],
        },
        "remote_endpoints": [],
        "context_limits": {},
        "fast_mode": True,
        "hot_load": True,
        "theme": "dark",
        "wire_style": "swirly",
        "mcp_servers": [
            {
                "id": "ordix_workspace",
                "nickname": "USB Workspace",
                "transport": "builtin_fs",
                "root_dir": OUTPUTS_DIR,
                "enabled": True,
                "tool_nicknames": {
                    "list_dir": "List Files",
                    "read_file": "Read File",
                    "write_file": "Write File",
                },
                "tool_policies": {
                    "list_dir": "auto",
                    "read_file": "auto",
                    "write_file": "ask",
                },
            }
        ],
    }


def load_settings() -> Dict[str, Any]:
    global _MEM_SETTINGS
    with SETTINGS_LOCK:
        if _MEM_SETTINGS is not None:
            return json.loads(json.dumps(_MEM_SETTINGS))
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                base = default_settings()
                base.update(data)
                base["context_limits"] = {
                    str(k): max(512, int(v))
                    for k, v in (data.get("context_limits") or {}).items()
                    if str(v).isdigit()
                }
                _MEM_SETTINGS = base
                return json.loads(json.dumps(_MEM_SETTINGS))
            except Exception:
                pass
        _MEM_SETTINGS = default_settings()
        write_json_atomic(SETTINGS_FILE, _MEM_SETTINGS)
        return json.loads(json.dumps(_MEM_SETTINGS))


def save_settings(cfg: Dict[str, Any]) -> Dict[str, Any]:
    global _MEM_SETTINGS
    with SETTINGS_LOCK:
        current: Dict[str, Any] = {}
        if _MEM_SETTINGS is not None:
            current = json.loads(json.dumps(_MEM_SETTINGS))
        elif os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    current = json.load(f)
            except Exception:
                pass

        merged = default_settings()
        merged.update(current)
        merged.update(cfg or {})

        locked_ctx = dict(current.get("context_limits") or {})
        for k, v in ((cfg or {}).get("context_limits") or {}).items():
            if str(v).isdigit():
                locked_ctx[str(k)] = max(512, int(v))
        merged["context_limits"] = locked_ctx

        _MEM_SETTINGS = merged
        write_json_atomic(SETTINGS_FILE, _MEM_SETTINGS)
        return json.loads(json.dumps(_MEM_SETTINGS))


# ---------------------------------------------------------------------------
# Pipeline State
# ---------------------------------------------------------------------------

def default_demo_state() -> Dict[str, Any]:
    return {
        "nodes": [
            {"id": "n1", "title": "Qwen 3.5-4B (Q4_K_M)", "engine": "ORDIX CORE", "sub": "4.2 GB VRAM", "live": True, "x": 60, "y": 115, "brain": "", "nickname": "Orchestrator", "mcp_tools": [], "max_tool_hops": 5, "demo": True},
            {"id": "n2", "title": "Qwen 3.5-4B [Worker A]", "engine": "LORA 20MB", "sub": "Slot 1", "live": True, "x": 340, "y": 45, "brain": "", "nickname": "Worker A", "mcp_tools": [], "max_tool_hops": 5, "demo": True},
            {"id": "n3", "title": "Qwen 3.5-4B [Worker B]", "engine": "LORA 20MB", "sub": "Slot 2", "live": True, "x": 340, "y": 205, "brain": "", "nickname": "Worker B", "mcp_tools": [], "max_tool_hops": 5, "demo": True},
            {"id": "n4", "title": "Qwen 3.5-4B [Verifier]", "engine": "STATE .MD", "sub": "Final Commit", "live": True, "x": 630, "y": 115, "brain": "", "nickname": "Verifier", "mcp_tools": [], "max_tool_hops": 5, "demo": True},
        ],
        "edges": [
            {"id": "1", "from": "n1", "to": "n2"},
            {"id": "2", "from": "n1", "to": "n3"},
            {"id": "3", "from": "n2", "to": "n4"},
            {"id": "4", "from": "n3", "to": "n4"},
        ],
    }


def normalize_node_brain(node: Dict[str, Any]) -> None:
    if "brain" not in node:
        paths = node.get("paths") or {}
        first_brain = next(
            (v for _, v in sorted(paths.items(), key=lambda kv: int(kv[0]) if str(kv[0]).isdigit() else 999) if v),
            "",
        )
        node["brain"] = first_brain
    node.setdefault("nickname", "")
    if not isinstance(node.get("mcp_tools"), list):
        node["mcp_tools"] = []
    try:
        node["max_tool_hops"] = max(1, min(15, int(node.get("max_tool_hops") or 5)))
    except Exception:
        node["max_tool_hops"] = 5
    if "context_limit" in node and node["context_limit"] is not None:
        try:
            node["context_limit"] = max(512, int(node["context_limit"]))
        except Exception:
            node["context_limit"] = None


def node_context_limit(node: Dict[str, Any], cfg: Optional[Dict[str, Any]] = None) -> int:
    if node and node.get("context_limit"):
        try:
            return max(512, int(node["context_limit"]))
        except Exception:
            pass
    cfg = cfg or load_settings()
    limits = cfg.get("context_limits") or {}
    nid = (node or {}).get("id", "")
    title = (node or {}).get("title", "")
    raw = limits.get(nid) or limits.get(title) or 8192
    try:
        return max(512, int(raw))
    except Exception:
        return 8192


def load_state() -> Dict[str, Any]:
    global _MEM_STATE
    with STATE_LOCK:
        if _MEM_STATE is not None:
            return json.loads(json.dumps(_MEM_STATE))
        if os.path.exists(STATE_FILE):
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    _MEM_STATE = json.load(f)
                for _n in _MEM_STATE.get("nodes", []):
                    normalize_node_brain(_n)
                return json.loads(json.dumps(_MEM_STATE))
            except Exception:
                pass
        _MEM_STATE = {"nodes": [], "edges": []}
        write_json_atomic(STATE_FILE, _MEM_STATE)
        return json.loads(json.dumps(_MEM_STATE))


def save_state(st: Dict[str, Any]) -> None:
    global _MEM_STATE
    with STATE_LOCK:
        _MEM_STATE = json.loads(json.dumps(st))
        write_json_atomic(STATE_FILE, _MEM_STATE)


def set_model_live_flag(key_or_mid: str, live: bool, key_fn: Callable[[Dict[str, Any]], str]) -> None:
    with STATE_LOCK:
        if not _MEM_STATE:
            return
        for n in _MEM_STATE.get("nodes", []):
            if not n.get("demo") and (key_fn(n) == key_or_mid or n.get("model_id") == key_or_mid):
                n["live"] = live


def merge_discovered_models(discovered: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    """Merges probed models into authoritative _MEM_STATE under STATE_LOCK."""
    if _MEM_STATE is None:
        load_state()
    with STATE_LOCK:
        assert _MEM_STATE is not None
        st = _MEM_STATE
        has_demo = any(n.get("demo") for n in st["nodes"])
        if has_demo and not discovered:
            return json.loads(json.dumps(st))

        changed = False
        if has_demo and discovered:
            st["nodes"] = [n for n in st["nodes"] if n.get("kind") == "logic"]
            keep_ids = {n["id"] for n in st["nodes"]}
            st["edges"] = [e for e in st["edges"] if e["from"] in keep_ids and e["to"] in keep_ids]
            changed = True

        valid_uids = set(discovered.keys())
        before_len = len(st["nodes"])
        st["nodes"] = [
            n for n in st["nodes"]
            if n.get("demo") or n.get("kind") == "logic" or (n.get("source_id") or n["id"]) in valid_uids
        ]
        if len(st["nodes"]) != before_len:
            valid_node_ids = {n["id"] for n in st["nodes"]}
            st["edges"] = [
                e for e in st["edges"]
                if e["from"] in valid_node_ids and e["to"] in valid_node_ids
            ]
            changed = True

        for uid, m in discovered.items():
            matching = [n for n in st["nodes"] if not n.get("demo") and (n.get("source_id") or n["id"]) == uid]
            if matching:
                updates = {
                    "source_id": uid,
                    "title": m["mid"],
                    "model_id": m.get("model_id", m["mid"]),
                    "engine": m["engine"],
                    "live": m["live"],
                    "sub": m["sub"],
                    "url": m["url"],
                    "kind": m["kind"],
                }
                for existing in matching:
                    if any(existing.get(k) != v for k, v in updates.items()):
                        existing.update(updates)
                        changed = True
            else:
                idx = len(st["nodes"])
                st["nodes"].append({
                    "id": uid,
                    "source_id": uid,
                    "is_clone": False,
                    "title": m["mid"],
                    "model_id": m.get("model_id", m["mid"]),
                    "engine": m["engine"],
                    "url": m["url"],
                    "kind": m["kind"],
                    "live": m["live"],
                    "sub": m["sub"],
                    "x": 60 + (idx % 3) * 280,
                    "y": 80 + (idx // 3) * 165,
                    "brain": "",
                    "nickname": "",
                    "context_limit": None,
                    "mcp_tools": [],
                    "max_tool_hops": 5,
                })
                changed = True

        if changed:
            write_json_atomic(STATE_FILE, st)
        return json.loads(json.dumps(st))


def merge_client_state(incoming: Dict[str, Any]) -> Dict[str, Any]:
    current = load_state()
    srv_by_id = {n["id"]: n for n in current.get("nodes", [])}
    srv_by_source: Dict[str, Dict[str, Any]] = {}
    for n in current.get("nodes", []):
        src_key = n.get("source_id") or n["id"]
        if src_key not in srv_by_source:
            srv_by_source[src_key] = n

    merged_nodes = []
    for cn in incoming.get("nodes", []):
        nid = cn.get("id")
        if cn.get("demo"):
            merged_nodes.append(cn)
        elif cn.get("kind") == "logic" and nid in srv_by_id:
            sn = dict(srv_by_id[nid])
            for field in ("x", "y", "nickname"):
                if field in cn:
                    sn[field] = cn[field]
            merged_nodes.append(sn)
        elif cn.get("kind") == "logic":
            merged_nodes.append(cn)
        elif nid in srv_by_id:
            sn = dict(srv_by_id[nid])
            for field in ("x", "y", "is_clone", "clone_label", "source_id", "brain", "nickname", "context_limit", "mcp_tools", "max_tool_hops"):
                if field in cn:
                    sn[field] = cn[field]
            merged_nodes.append(sn)
        elif cn.get("is_clone") and (cn.get("source_id") in srv_by_source):
            base = dict(srv_by_source[cn["source_id"]])
            base["id"] = nid
            base["source_id"] = cn["source_id"]
            base["is_clone"] = True
            base["clone_label"] = cn.get("clone_label") or "Clone"
            base["nickname"] = cn.get("nickname") or ""
            base["brain"] = cn.get("brain") or ""
            base["x"] = cn.get("x", base.get("x", 60) + 260)
            base["y"] = cn.get("y", base.get("y", 60))
            base["context_limit"] = cn.get("context_limit")
            base["mcp_tools"] = list(cn.get("mcp_tools") or [])
            base["max_tool_hops"] = int(cn.get("max_tool_hops") or 5)
            base.pop("paths", None)
            merged_nodes.append(base)
        else:
            merged_nodes.append(cn)

    valid_ids = {n["id"] for n in merged_nodes}
    merged_edges = [
        e for e in (incoming.get("edges") or [])
        if e.get("from") in valid_ids and e.get("to") in valid_ids
    ]
    return {"nodes": merged_nodes, "edges": merged_edges}


def switch_node_model(node_id: str, target_model: Dict[str, Any]) -> Tuple[bool, Dict[str, Any], str]:
    """
    Switches a canvas node to another model on the device:
      - If target model is already present on canvas -> converts this node into a Clone of it
      - If target model is not yet on canvas         -> converts this node into a Base Node for it
    Preserves x, y, brain, nickname, context_limit, mcp_tools, edges, and Toll routes.
    """
    if _MEM_STATE is None:
        load_state()
    with STATE_LOCK:
        assert _MEM_STATE is not None
        st = _MEM_STATE
        node = next((n for n in st["nodes"] if n["id"] == node_id and n.get("kind") != "logic"), None)
        if not node:
            return False, json.loads(json.dumps(st)), "Node not found"

        target_uid = target_model["uid"]
        old_id = node["id"]

        if (node.get("source_id") or old_id) == target_uid and not node.get("demo"):
            return True, json.loads(json.dumps(st)), ""

        existing_same = [
            n for n in st["nodes"]
            if n["id"] != old_id
            and not n.get("demo")
            and n.get("kind") != "logic"
            and (n.get("source_id") or n["id"]) == target_uid
        ]

        if existing_same:
            is_clone = True
            new_id = f"{target_uid}__clone_{int(time.time() * 1000)}_{uuid.uuid4().hex[:4]}"
            clone_label = f"Clone #{len(existing_same) + 1}"
        else:
            is_clone = False
            new_id = target_uid
            clone_label = None

        node["id"] = new_id
        node["source_id"] = target_uid
        node["is_clone"] = is_clone
        if clone_label:
            node["clone_label"] = clone_label
        else:
            node.pop("clone_label", None)

        node["title"] = target_model["mid"]
        node["model_id"] = target_model.get("model_id", target_model["mid"])
        node["engine"] = target_model["engine"]
        node["url"] = target_model["url"]
        node["kind"] = target_model["kind"]
        node["live"] = target_model["live"]
        node["sub"] = target_model["sub"]
        node.pop("demo", None)

        if old_id != new_id:
            for e in st.get("edges", []):
                if e.get("from") == old_id:
                    e["from"] = new_id
                if e.get("to") == old_id:
                    e["to"] = new_id
            for ln in st.get("nodes", []):
                if ln.get("kind") == "logic" and ln.get("logic_type") == "toll":
                    routes = (ln.get("config") or {}).get("routes")
                    if isinstance(routes, dict):
                        new_routes = {}
                        for k, targets in routes.items():
                            nk = new_id if k == old_id else k
                            new_routes[nk] = [new_id if t == old_id else t for t in (targets or [])]
                        ln["config"]["routes"] = new_routes

        write_json_atomic(STATE_FILE, st)
        return True, json.loads(json.dumps(st)), ""


def resolve_logic_nodes(ids: Optional[List[str]]) -> List[Dict[str, Any]]:
    if not ids:
        return []
    st = load_state()
    by_id = {n["id"]: n for n in st.get("nodes", []) if n.get("kind") == "logic"}
    return [by_id[i] for i in ids if i in by_id]


def save_cursor_updates(read_nodes: List[Dict[str, Any]]) -> None:
    if not read_nodes:
        return
    st = load_state()
    by_id = {n["id"]: n for n in read_nodes}
    changed = False
    for n in st.get("nodes", []):
        if n["id"] in by_id:
            n["config"] = by_id[n["id"]].get("config", {})
            changed = True
    if changed:
        save_state(st)


# ---------------------------------------------------------------------------
# Brains (.md)
# ---------------------------------------------------------------------------

def safe_brain_filename(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_\- ]+", "", name).strip() or "UnnamedBrain"
    return clean + ".md"


def ensure_central_brain() -> None:
    os.makedirs(BRAINS_DIR, exist_ok=True)
    fpath = os.path.join(BRAINS_DIR, f"{CENTRAL_BRAIN_NAME}.md")
    if not os.path.exists(fpath):
        write_text_atomic(fpath, CENTRAL_BRAIN_DEFAULT)


def list_brains() -> List[Dict[str, Any]]:
    ensure_central_brain()
    out = []
    for fname in sorted(os.listdir(BRAINS_DIR)):
        if not fname.endswith(".md"):
            continue
        fpath = os.path.join(BRAINS_DIR, fname)
        name = fname[:-3]
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                text = f.read()
            headings = [line.lstrip("#").strip() for line in text.splitlines() if line.startswith("#")]
            out.append({
                "name": name,
                "path": fpath,
                "fixed": name.upper() == CENTRAL_BRAIN_NAME,
                "size": os.path.getsize(fpath),
                "content": text,
                "headings": headings,
            })
        except Exception:
            pass
    out.sort(key=lambda b: (0 if b["fixed"] else 1, b["name"].lower()))
    return out


def open_local_brain_file(name: str) -> None:
    ensure_central_brain()
    clean_name = safe_brain_filename(name)[:-3]
    encoded = urllib.parse.quote(clean_name)
    webbrowser.open(f"http://127.0.0.1:{PORT}/md_editor?name={encoded}")


def get_brain_prompt(role_name: str) -> str:
    if not role_name:
        return ""
    fpath = os.path.join(BRAINS_DIR, safe_brain_filename(role_name))
    if os.path.exists(fpath):
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                return f.read().strip()
        except Exception:
            pass
    return ""


def append_learned_knowledge(brain_name: str, topic: str, learned_md: str) -> None:
    if not brain_name:
        return
    fpath = os.path.join(BRAINS_DIR, safe_brain_filename(brain_name))
    timestamp = time.strftime("%Y-%m-%d %H:%M")
    block = f"\n\n## Learned: {topic[:60]} ({timestamp})\n{learned_md.strip()}\n"
    with open(fpath, "a", encoding="utf-8") as f:
        f.write(block)


def sync_brain_bindings(old_name: str, new_name: str = "") -> None:
    if not old_name:
        return
    st = load_state()
    changed = False
    for node in st.get("nodes", []):
        if node.get("brain") == old_name:
            node["brain"] = new_name
            changed = True
        paths = node.get("paths") or {}
        for k, v in list(paths.items()):
            if v == old_name:
                paths[k] = new_name
                changed = True
    if changed:
        save_state(st)


# ---------------------------------------------------------------------------
# Layouts
# ---------------------------------------------------------------------------

def safe_layout_name(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_\- ]+", "", (name or "")).strip()
    return clean or f"layout_{int(time.time())}"


def list_layouts() -> List[Dict[str, Any]]:
    os.makedirs(LAYOUTS_DIR, exist_ok=True)
    out = []
    for fname in sorted(os.listdir(LAYOUTS_DIR)):
        if not fname.endswith(".json"):
            continue
        fpath = os.path.join(LAYOUTS_DIR, fname)
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
            nodes = data.get("nodes") or []
            edges = data.get("edges") or []
            brains = sorted({
                b for n in nodes
                for b in ([n.get("brain")] + list((n.get("paths") or {}).values()))
                if b
            })
            out.append({
                "name": fname[:-5],
                "nodes": len(nodes),
                "edges": len(edges),
                "brains": brains,
                "updated": os.path.getmtime(fpath),
            })
        except Exception:
            pass
    out.sort(key=lambda x: x["updated"], reverse=True)
    return out


def save_layout(name: str) -> Dict[str, str]:
    clean = safe_layout_name(name)
    write_json_atomic(os.path.join(LAYOUTS_DIR, f"{clean}.json"), load_state())
    return {"name": clean}


def apply_layout(name: str, probe_fn: Callable[[], Dict[str, Any]]) -> Tuple[bool, Dict[str, Any], List[str]]:
    clean = safe_layout_name(name)
    fpath = os.path.join(LAYOUTS_DIR, f"{clean}.json")
    if not os.path.exists(fpath):
        return False, load_state(), ["Layout file not found"]
    with open(fpath, "r", encoding="utf-8") as f:
        saved = json.load(f)

    saved_nodes = saved.get("nodes") or []
    saved_edges = saved.get("edges") or []

    if saved_nodes and all(n.get("demo") for n in saved_nodes):
        save_state({"nodes": saved_nodes, "edges": saved_edges})
        return True, load_state(), []

    live_state = probe_fn()
    base_templates: Dict[str, Dict[str, Any]] = {}
    by_title: Dict[str, Dict[str, Any]] = {}
    for n in live_state.get("nodes", []):
        src = n.get("source_id") or n["id"]
        if src not in base_templates:
            base_templates[src] = dict(n)
            by_title[n.get("title", "")] = dict(n)

    restored_nodes = []
    used_sources = set()
    id_map: Dict[str, str] = {}
    missing: List[str] = []

    for sn in saved_nodes:
        if sn.get("kind") == "logic":
            restored_nodes.append(dict(sn))
            id_map[sn["id"]] = sn["id"]
            continue
        src_key = sn.get("source_id") or sn.get("id")
        tpl = base_templates.get(src_key) or by_title.get(sn.get("title", ""))
        if not tpl:
            missing.append(sn.get("title") or sn.get("id") or "Unknown model")
            continue
        node_copy = dict(tpl)
        is_clone = bool(sn.get("is_clone")) or (tpl["id"] in used_sources)
        node_copy["source_id"] = tpl.get("source_id") or tpl["id"]
        node_copy["is_clone"] = is_clone
        if is_clone:
            node_copy["id"] = sn.get("id") or f"{node_copy['source_id']}__clone_{len(restored_nodes) + 1}"
            node_copy["clone_label"] = sn.get("clone_label") or f"Clone #{len(restored_nodes) + 1}"
        else:
            node_copy["id"] = node_copy["source_id"]
            node_copy.pop("clone_label", None)
        node_copy["x"] = sn.get("x", tpl.get("x", 60))
        node_copy["y"] = sn.get("y", tpl.get("y", 60))
        normalize_node_brain(sn)
        node_copy["brain"] = sn.get("brain") or ""
        node_copy["nickname"] = sn.get("nickname") or ""
        node_copy["context_limit"] = sn.get("context_limit")
        node_copy["mcp_tools"] = list(sn.get("mcp_tools") or [])
        node_copy["max_tool_hops"] = int(sn.get("max_tool_hops") or 5)
        node_copy.pop("paths", None)
        used_sources.add(node_copy["source_id"])
        id_map[sn["id"]] = node_copy["id"]
        restored_nodes.append(node_copy)

    for src, tpl in base_templates.items():
        if src not in used_sources:
            extra = dict(tpl)
            extra["id"] = src
            extra["source_id"] = src
            extra["is_clone"] = False
            extra.pop("clone_label", None)
            extra["brain"] = ""
            extra["nickname"] = ""
            extra["context_limit"] = None
            extra["mcp_tools"] = []
            extra["max_tool_hops"] = 5
            extra.pop("paths", None)
            restored_nodes.append(extra)

    new_edges = []
    for e in saved_edges:
        src = id_map.get(e.get("from"))
        dst = id_map.get(e.get("to"))
        if src and dst:
            new_edges.append({"id": str(e.get("id", len(new_edges) + 1)), "from": src, "to": dst})

    updated = {"nodes": restored_nodes, "edges": new_edges}
    save_state(updated)
    return True, updated, missing
