from concurrent.futures import ThreadPoolExecutor
import http.client
import http.server
import json
import os
import re
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webview                                                     
import shutil
import faulthandler
import sys
import traceback

from .chat_store import ChatStore
from . import logic_engine as le
from .home import HOME_HTML
from .config import CONFIG_HTML
from .chat import CHAT_HTML
from .brains import BRAINS_HTML
from .md_editor import MD_EDITOR_HTML
from .settings import SETTINGS_HTML
from .chat_store import ChatStore

PORT = 8765
MANAGED_LLAMA_PORT = 8082
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_FILE = os.path.join(BASE_DIR, "ordix_pipeline.json")
SETTINGS_FILE = os.path.join(BASE_DIR, "ordix_settings.json")
LLAMA_LOG_FILE = os.path.join(BASE_DIR, "llama_server.log")
BRAINS_DIR = os.path.join(BASE_DIR, "brains")
MODELS_DIR = os.path.join(BASE_DIR, "models")
CHATS_DIR = os.path.join(BASE_DIR, "chats")
OUTPUTS_DIR = os.path.join(BASE_DIR, "outputs")
LAYOUTS_DIR = os.path.join(BASE_DIR, "layouts")
for _d in (CHATS_DIR, BRAINS_DIR, MODELS_DIR, OUTPUTS_DIR, LAYOUTS_DIR):
    os.makedirs(_d, exist_ok=True)

CHAT_STORE = ChatStore(CHATS_DIR, keep_active=15, max_days=7)

DOWNLOAD_LOCK = threading.Lock()
DOWNLOAD_JOBS = {}
CENTRAL_BRAIN_NAME = "ORDIX"
CENTRAL_BRAIN_DEFAULT = (
    "# ORDIX Central Brain\n\n"
    "Core orchestration memory and global system directives for all pipelines.\n"
)

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
BASE_PORTS = {8089, 9931, MANAGED_LLAMA_PORT, 8080, 8000, 1234, 11434, 1337, 5000, 5001, 7860}

STATE_LOCK = threading.Lock()
SETTINGS_LOCK = threading.Lock()
LLAMA_LOCK = threading.Lock()

MEM_STATE = None
MEM_SETTINGS = None
CACHED_GPU = "Scanning GPU..."
MODEL_TELEMETRY = {}

ACTIVE_LLAMA_PROC = None
ACTIVE_LLAMA_MODEL = None
ACTIVE_LLAMA_CTX = 8192
ACTIVE_LLAMA_READY = False
LAST_LOAD_ERRORS = {}
CRASH_LOG_FILE = os.path.join(BASE_DIR, "ordix_crash.log")
LOADING_STATES = {}  # source_id/model_id -> "loading" | "unloading"
LOCAL_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_CACHED_LLAMA_CANDIDATES = None  

def _write_json_atomic(path: str, data: dict):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def _write_text_atomic(path: str, text: str):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def _is_port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.08) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False

def _read_llama_log_tail(max_chars: int = 160) -> str:
    if not os.path.exists(LLAMA_LOG_FILE):
        return ""
    try:
        with open(LLAMA_LOG_FILE, "r", encoding="utf-8", errors="ignore") as f:
            lines = [ln.strip() for ln in f.read().splitlines() if ln.strip()]
        if not lines:
            return ""
        return lines[-1][:max_chars]
    except Exception:
        return ""


def default_settings() -> dict:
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
    }



def load_settings() -> dict:
    global MEM_SETTINGS
    with SETTINGS_LOCK:
        if MEM_SETTINGS is not None:
            return json.loads(json.dumps(MEM_SETTINGS))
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
                    MEM_SETTINGS = base
                    return json.loads(json.dumps(MEM_SETTINGS))
            except Exception:
                pass
        MEM_SETTINGS = default_settings()
        _write_json_atomic(SETTINGS_FILE, MEM_SETTINGS)
        return json.loads(json.dumps(MEM_SETTINGS))


def save_settings(cfg: dict):
    global MEM_SETTINGS
    with SETTINGS_LOCK:
        current = {}
        if MEM_SETTINGS is not None:
            current = json.loads(json.dumps(MEM_SETTINGS))
        elif os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    current = json.load(f)
            except Exception:
                pass

        merged = default_settings()
        merged.update(current)
        merged.update(cfg or {})

        # Lock and merge context_limits so partial saves never wipe saved token limits
        locked_ctx = dict(current.get("context_limits") or {})
        for k, v in ((cfg or {}).get("context_limits") or {}).items():
            if str(v).isdigit():
                locked_ctx[str(k)] = max(512, int(v))
        merged["context_limits"] = locked_ctx

        MEM_SETTINGS = merged
        _write_json_atomic(SETTINGS_FILE, MEM_SETTINGS)


def _safe_brain_filename(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_\- ]+", "", name).strip() or "UnnamedBrain"
    return clean + ".md"


def ensure_central_brain():
    os.makedirs(BRAINS_DIR, exist_ok=True)
    fpath = os.path.join(BRAINS_DIR, f"{CENTRAL_BRAIN_NAME}.md")
    if not os.path.exists(fpath):
        _write_text_atomic(fpath, CENTRAL_BRAIN_DEFAULT)


def list_brains() -> list[dict]:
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


def open_local_brain_file(name: str):
    ensure_central_brain()
    clean_name = _safe_brain_filename(name)[:-3]
    encoded = urllib.parse.quote(clean_name)
    webview.create_window(
        title=f"ORDIX // {clean_name}.md",
        url=f"http://127.0.0.1:{PORT}/md_editor?name={encoded}",
        width=980,
        height=680,
        min_size=(640, 440),
        resizable=True,
        background_color="#121316",
    )


def get_brain_prompt(role_name: str) -> str:
    if not role_name:
        return ""
    fpath = os.path.join(BRAINS_DIR, _safe_brain_filename(role_name))
    if os.path.exists(fpath):
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                return f.read().strip()
        except Exception:
            pass
    return ""


def append_learned_knowledge(brain_name: str, topic: str, learned_md: str):
    if not brain_name:
        return
    fpath = os.path.join(BRAINS_DIR, _safe_brain_filename(brain_name))
    timestamp = time.strftime("%Y-%m-%d %H:%M")
    block = f"\n\n## Learned: {topic[:60]} ({timestamp})\n{learned_md.strip()}\n"
    with open(fpath, "a", encoding="utf-8") as f:
        f.write(block)


def default_demo_state() -> dict:
    return {
        "nodes": [
            {"id": "n1", "title": "Qwen 3.5-4B (Q4_K_M)", "engine": "ORDIX CORE", "sub": "4.2 GB VRAM", "live": True, "x": 60, "y": 115, "brain": "", "nickname": "Orchestrator", "demo": True},
            {"id": "n2", "title": "Qwen 3.5-4B [Worker A]", "engine": "LORA 20MB", "sub": "Slot 1", "live": True, "x": 340, "y": 45, "brain": "", "nickname": "Worker A", "demo": True},
            {"id": "n3", "title": "Qwen 3.5-4B [Worker B]", "engine": "LORA 20MB", "sub": "Slot 2", "live": True, "x": 340, "y": 205, "brain": "", "nickname": "Worker B", "demo": True},
            {"id": "n4", "title": "Qwen 3.5-4B [Verifier]", "engine": "STATE .MD", "sub": "Final Commit", "live": True, "x": 630, "y": 115, "brain": "", "nickname": "Verifier", "demo": True},
        ],
        "edges": [
            {"id": "1", "from": "n1", "to": "n2"},
            {"id": "2", "from": "n1", "to": "n3"},
            {"id": "3", "from": "n2", "to": "n4"},
            {"id": "4", "from": "n3", "to": "n4"},
        ],
    }


def _normalize_node_brain(node: dict):
    """Migrates legacy path-number bindings and ensures per-node fields exist."""
    if "brain" not in node:
        paths = node.get("paths") or {}
        first_brain = next((v for _, v in sorted(paths.items(), key=lambda kv: int(kv[0]) if str(kv[0]).isdigit() else 999) if v), "")
        node["brain"] = first_brain
    node.setdefault("nickname", "")
    if "context_limit" in node and node["context_limit"] is not None:
        try:
            node["context_limit"] = max(512, int(node["context_limit"]))
        except Exception:
            node["context_limit"] = None


def _node_context_limit(node: dict, cfg: dict | None = None) -> int:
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




def load_state() -> dict:
    global MEM_STATE
    with STATE_LOCK:
        if MEM_STATE is not None:
            return json.loads(json.dumps(MEM_STATE))
        if os.path.exists(STATE_FILE):
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    MEM_STATE = json.load(f)
                    for _n in MEM_STATE.get("nodes", []):
                        _normalize_node_brain(_n)
                    return json.loads(json.dumps(MEM_STATE))
            except Exception:
                pass
        MEM_STATE = {"nodes": [], "edges": []}
    save_state(MEM_STATE)
    return json.loads(json.dumps(MEM_STATE))


def save_state(st: dict):
    global MEM_STATE
    with STATE_LOCK:
        MEM_STATE = json.loads(json.dumps(st))
        _write_json_atomic(STATE_FILE, MEM_STATE)


def get_listening_ports() -> list[int]:
    cfg = load_settings()
    configured_ports = {
        int(p)
        for plist in cfg.get("provider_ports", {}).values()
        for p in plist
        if str(p).isdigit()
    }
    allowed_ports = (BASE_PORTS | configured_ports) - {PORT}
    active = set(configured_ports) - {PORT}
    try:
        out = subprocess.check_output(
            ["netstat", "-ano", "-p", "TCP"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=1.5,
            creationflags=NO_WINDOW,
        )
        for line in out.splitlines():
            if "LISTENING" not in line:
                continue
            parts = line.split()
            if len(parts) >= 2 and any(b in parts[1] for b in ("127.0.0.1:", "0.0.0.0:", "[::]:", "[::1]:")):
                try:
                    p = int(parts[1].rsplit(":", 1)[1])
                    if p in allowed_ports:
                        active.add(p)
                except ValueError:
                    pass
    except Exception:
        active |= allowed_ports
    return sorted(active)



def _get_llama_candidates() -> list[str]:
    global _CACHED_LLAMA_CANDIDATES
    if _CACHED_LLAMA_CANDIDATES is not None:
        return list(_CACHED_LLAMA_CANDIDATES)
    env_bin = os.environ.get("ORDIX_LLAMA_SERVER", "").strip()
    cuda_bin = os.path.join(BASE_DIR, "tools", "llama-cuda", "llama-server.exe")
    vulkan_bin = os.path.join(BASE_DIR, "tools", "llama-vulkan", "llama-server.exe")

    has_nvidia = False
    try:
        subprocess.check_output(["nvidia-smi"], stderr=subprocess.DEVNULL, timeout=1.0, creationflags=NO_WINDOW)
        has_nvidia = True
    except Exception:
        pass

    ordered = [env_bin, cuda_bin, vulkan_bin] if has_nvidia else [env_bin, vulkan_bin, cuda_bin]
    _CACHED_LLAMA_CANDIDATES = [p for p in ordered if p and os.path.exists(p)]
    return list(_CACHED_LLAMA_CANDIDATES)

def _set_model_live_flag(source_or_model_key: str, live: bool):
    with STATE_LOCK:
        if not MEM_STATE:
            return
        for n in MEM_STATE.get("nodes", []):
            if not n.get("demo") and (_model_key(n) == source_or_model_key or n.get("model_id") == source_or_model_key):
                n["live"] = live

def _kill_port_owner(port: int):
    try:
        out = subprocess.check_output(
            ["netstat", "-ano", "-p", "TCP"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=1.5,
            creationflags=NO_WINDOW,
        )
        pids = set()
        for line in out.splitlines():
            if "LISTENING" not in line:
                continue
            parts = line.split()
            if len(parts) >= 5 and parts[1].endswith(f":{port}"):
                pid = parts[-1]
                if pid.isdigit() and int(pid) != os.getpid():
                    pids.add(pid)
        for pid in pids:
            subprocess.run(
                ["taskkill", "/F", "/PID", pid],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=3,
                creationflags=NO_WINDOW,
            )
        if pids:
            time.sleep(0.5)
    except Exception:
        pass


def _open_llama_log():
    for _ in range(4):
        try:
            return open(LLAMA_LOG_FILE, "wb")
        except PermissionError:
            time.sleep(0.25)
    try:
        return open(LLAMA_LOG_FILE, "ab")
    except Exception:
        return None


def _stop_managed_llama(clear_orphans: bool = False):
    global ACTIVE_LLAMA_PROC, ACTIVE_LLAMA_MODEL, ACTIVE_LLAMA_READY
    prev_model = ACTIVE_LLAMA_MODEL
    ACTIVE_LLAMA_READY = False
    if ACTIVE_LLAMA_PROC is not None:
        try:
            ACTIVE_LLAMA_PROC.terminate()
            ACTIVE_LLAMA_PROC.wait(timeout=2.5)
        except Exception:
            try:
                ACTIVE_LLAMA_PROC.kill()
                ACTIVE_LLAMA_PROC.wait(timeout=1.0)
            except Exception:
                pass
    ACTIVE_LLAMA_PROC = None
    ACTIVE_LLAMA_MODEL = None
    if prev_model:
        _set_model_live_flag(prev_model, False)

    if clear_orphans and _is_port_open(MANAGED_LLAMA_PORT, timeout=0.08):
        _kill_port_owner(MANAGED_LLAMA_PORT)


def _scan_usb_models() -> list[dict]:
    if not os.path.isdir(MODELS_DIR):
        return []
    found = []
    for root, _, files in os.walk(MODELS_DIR):
        for fname in sorted(files):
            lower = fname.lower()
            if not lower.endswith(".gguf") or lower.startswith("mmproj") or lower.endswith(".part"):
                continue
            full_path = os.path.abspath(os.path.join(root, fname))
            rel_path = os.path.relpath(full_path, MODELS_DIR).replace("\\", "/")
            size_gb = round(os.path.getsize(full_path) / (1024 ** 3), 2)
            uid = f"http://127.0.0.1:{MANAGED_LLAMA_PORT}::{rel_path}"
            proc = ACTIVE_LLAMA_PROC
            is_live = (
                ACTIVE_LLAMA_READY
                and proc is not None
                and proc.poll() is None
                and ACTIVE_LLAMA_MODEL == full_path
            )
            pending = LOADING_STATES.get(uid) or LOADING_STATES.get(full_path)
            if pending == "loading":
                sub = f"Loading into VRAM... ({size_gb} GB)"
            elif pending == "unloading":
                sub = f"Unloading... ({size_gb} GB)"
            elif is_live:
                sub = f"LIVE • In VRAM ({size_gb} GB)"
            elif LAST_LOAD_ERRORS.get(uid):
                sub = f"ERR • {LAST_LOAD_ERRORS[uid]}"
            else:
                sub = f"STANDBY • On USB ({size_gb} GB)"
            found.append({
                "uid": uid,
                "mid": os.path.basename(fname),
                "model_id": full_path,
                "engine": "llama.cpp (USB)",
                "url": f"http://127.0.0.1:{MANAGED_LLAMA_PORT}",
                "kind": "llamacpp_router",
                "live": is_live,
                "sub": sub,
            })
    return found



def _fetch_json(url: str, timeout: float) -> dict | list | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def _probe_single_target(target: tuple[int, str, bool]) -> list[dict]:
    port, host, is_remote = target
    # Local port 8082 is exclusively managed via _scan_usb_models()
    if not is_remote and port == MANAGED_LLAMA_PORT:
        return []

    base_url = f"http://{host}:{port}"
    canonical_host = base_url if is_remote else f"http://127.0.0.1:{port}"
    tag_suffix = f"{host}:{port}" if is_remote else str(port)
    timeout_s = 0.6 if is_remote else 0.18
    results = []

    if port == 11434:
        ps_data = _fetch_json(f"{base_url}/api/ps", timeout_s) or {}
        loaded_names = {
            item.get("name") or item.get("model")
            for item in ps_data.get("models", [])
            if item.get("name") or item.get("model")
        }
        tags_data = _fetch_json(f"{base_url}/api/tags", timeout_s)
        if isinstance(tags_data, dict):
            for item in tags_data.get("models", []):
                mid = item.get("name") or item.get("model") or "ollama-model"
                is_live = mid in loaded_names
                details = item.get("details") or {}
                quant = details.get("quantization_level") or details.get("parameter_size") or ""
                results.append({
                    "uid": f"{canonical_host}::{mid}",
                    "mid": mid,
                    "model_id": mid,
                    "engine": f"{'Remote ' if is_remote else ''}Ollama ({tag_suffix})",
                    "url": base_url,
                    "kind": "ollama",
                    "live": is_live,
                    "sub": f"{'LIVE • In VRAM' if is_live else 'STANDBY • Downloaded'} {quant}".strip(),
                })
            return results

    lms_data = _fetch_json(f"{base_url}/api/v0/models", timeout_s)
    if isinstance(lms_data, dict) and "data" in lms_data:
        for item in lms_data.get("data", []):
            if item.get("type") == "embeddings":
                continue
            mid = item.get("id") or "lmstudio-model"
            is_live = item.get("state") == "loaded"
            quant = item.get("quantization") or ""
            results.append({
                "uid": f"{canonical_host}::{mid}",
                "mid": mid,
                "model_id": mid,
                "engine": f"{'Remote ' if is_remote else ''}LM Studio ({tag_suffix})",
                "url": base_url,
                "kind": "lmstudio",
                "live": is_live,
                "sub": f"{'LIVE • In VRAM' if is_live else 'STANDBY • Downloaded'} {quant}".strip(),
            })
        return results

    oai_data = _fetch_json(f"{base_url}/v1/models", timeout_s)
    if isinstance(oai_data, dict):
        for item in oai_data.get("data", []):
            raw_id = item.get("id") or item.get("name") or "local-model"
            if raw_id.lower().startswith("mmproj"):
                continue
            mid = os.path.basename(raw_id)
            owner = "Tailscale/LAN" if is_remote else (item.get("owned_by") or "llama.cpp")
            results.append({
                "uid": f"{canonical_host}::{raw_id}",
                "mid": mid,
                "model_id": raw_id,
                "engine": f"{owner} ({tag_suffix})",
                "url": base_url,
                "kind": "openai",
                "live": True,
                "sub": f"LIVE • {tag_suffix}",
            })

    return results

def _model_key(node: dict | None) -> str:
    if not node:
        return ""
    if node.get("source_id"):
        return str(node["source_id"])
    return f"{node.get('url', '')}::{node.get('model_id') or node.get('title', '')}"


def _same_underlying_model(a: dict | None, b: dict | None) -> bool:
    return bool(a and b and _model_key(a) == _model_key(b))


def _unload_other_live_models(current_node: dict) -> list[str]:
    """Unloads any currently live model whose underlying model differs from current_node."""
    unloaded = []
    seen_keys = set()
    st = load_state()
    for other in st.get("nodes", []):
        if other.get("demo") or other.get("kind") == "logic" or not other.get("live"):
            continue
        if _same_underlying_model(other, current_node):
            continue
        key = _model_key(other)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        unload_model_from_vram(other)
        unloaded.append(other.get("title") or key)
    return unloaded



def probe_live_models(state: dict | None = None) -> dict:
    # 1. Probe network/USB FIRST without holding a stale copy of node positions
    ports = get_listening_ports()
    targets = [(p, h, False) for p in ports for h in ("127.0.0.1", "[::1]")]

    cfg = load_settings()
    for ep in cfg.get("remote_endpoints", []):
        if ":" in ep:
            rhost, rport = ep.rsplit(":", 1)
            if rport.isdigit():
                targets.append((int(rport), rhost.strip(), True))

    discovered = {}
    if targets:
        with ThreadPoolExecutor(max_workers=min(16, len(targets))) as pool:
            for batch in pool.map(_probe_single_target, targets):
                for m in batch:
                    uid = m["uid"]
                    if uid not in discovered or m["live"]:
                        discovered[uid] = m

    for usb_m in _scan_usb_models():
        discovered[usb_m["uid"]] = usb_m

    # 2. Merge ONLY into the fresh authoritative MEM_STATE under STATE_LOCK
    if MEM_STATE is None:
        load_state()
    with STATE_LOCK:
        st = MEM_STATE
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
                })
                changed = True

        if changed:
            _write_json_atomic(STATE_FILE, st)
        return json.loads(json.dumps(st))



def get_gpu_stats() -> str:
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.used,memory.total,temperature.gpu", "--format=csv,noheader,nounits"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=1.5,
            creationflags=NO_WINDOW,
        ).strip().splitlines()[0]
        name, used, total, temp = [x.strip() for x in out.split(",")]
        return f"{name} • {used}/{total} MB • {temp}°C"
    except Exception:
        return "Local GPU Ready"


def _background_scanner():
    global CACHED_GPU
    while True:
        try:
            CACHED_GPU = get_gpu_stats()
            probe_live_models()
        except Exception:
            pass
        time.sleep(3.0)


def _is_usb_model_running(mid: str, desired_ctx: int) -> bool:
    return (
        ACTIVE_LLAMA_READY
        and ACTIVE_LLAMA_PROC is not None
        and ACTIVE_LLAMA_PROC.poll() is None
        and ACTIVE_LLAMA_MODEL == mid
        and ACTIVE_LLAMA_CTX == desired_ctx
    )


def load_model_into_vram(node: dict) -> tuple[bool, str]:
    global ACTIVE_LLAMA_PROC, ACTIVE_LLAMA_MODEL, ACTIVE_LLAMA_CTX, ACTIVE_LLAMA_READY
    cfg = load_settings()
    desired_ctx = _node_context_limit(node, cfg)

    if node.get("demo"):
        return True, ""

    kind = node.get("kind")
    node_id = node.get("source_id") or node.get("id", "")
    mid = node.get("model_id") or node.get("title", "")
    base_url = node.get("url", f"http://127.0.0.1:{MANAGED_LLAMA_PORT}")

    if kind == "llamacpp_router":
        with LLAMA_LOCK:
            if _is_usb_model_running(mid, desired_ctx):
                return True, ""
            if not os.path.exists(mid):
                err = f"GGUF not found: {os.path.basename(mid)}"
                LAST_LOAD_ERRORS[node_id] = err
                return False, err

            candidates = _get_llama_candidates()
            if not candidates:
                err = "llama-server.exe missing in tools/"
                LAST_LOAD_ERRORS[node_id] = err
                return False, err

            LAST_LOAD_ERRORS.pop(node_id, None)
            last_err = "llama-server exited early (see llama_server.log)"

            for llama_bin in candidates:
                _stop_managed_llama(clear_orphans=True)
                ACTIVE_LLAMA_CTX = desired_ctx
                ACTIVE_LLAMA_READY = False

                log_f = _open_llama_log()
                try:
                    ACTIVE_LLAMA_PROC = subprocess.Popen(
                        [
                            llama_bin,
                            "-m", mid,
                            "--host", "127.0.0.1",
                            "--port", str(MANAGED_LLAMA_PORT),
                            "-ngl", "99",
                            "-c", str(desired_ctx),
                            "-np", "1",
                            "--no-warmup",
                        ],
                        stdin=subprocess.DEVNULL,
                        stdout=log_f if log_f else subprocess.DEVNULL,
                        stderr=subprocess.STDOUT,
                        cwd=os.path.dirname(llama_bin),
                        creationflags=NO_WINDOW,
                    )
                    ACTIVE_LLAMA_MODEL = mid
                except Exception as e:
                    last_err = f"Spawn failed: {str(e)[:80]}"
                    _stop_managed_llama()
                    continue
                finally:
                    if log_f:
                        log_f.close()

                started_ok = False
                for _ in range(300):
                    if ACTIVE_LLAMA_PROC.poll() is not None:
                        last_err = _read_llama_log_tail(100) or f"{os.path.basename(os.path.dirname(llama_bin))} exited early"
                        break
                    conn = None
                    try:
                        conn = http.client.HTTPConnection("127.0.0.1", MANAGED_LLAMA_PORT, timeout=0.2)
                        conn.request("GET", "/health")
                        resp = conn.getresponse()
                        resp.read()
                        if resp.status == 200:
                            started_ok = True
                            break
                    except Exception:
                        pass
                    finally:
                        if conn:
                            try:
                                conn.close()
                            except Exception:
                                pass
                    time.sleep(0.12)
                else:
                    last_err = _read_llama_log_tail(100) or "Timed out loading model into VRAM"

                if started_ok:
                    ACTIVE_LLAMA_READY = True
                    LAST_LOAD_ERRORS.pop(node_id, None)
                    _set_model_live_flag(mid, True)
                    return True, ""

                _stop_managed_llama(clear_orphans=True)


                started_ok = False
                for _ in range(300):
                    if ACTIVE_LLAMA_PROC.poll() is not None:
                        last_err = _read_llama_log_tail(100) or f"{os.path.basename(os.path.dirname(llama_bin))} exited early"
                        break
                    try:
                        conn = http.client.HTTPConnection("127.0.0.1", MANAGED_LLAMA_PORT, timeout=0.2)
                        conn.request("GET", "/health")
                        resp = conn.getresponse()
                        resp.read()
                        conn.close()
                        if resp.status == 200:
                            started_ok = True
                            break
                    except Exception:
                        pass
                    time.sleep(0.12)
                else:
                    last_err = _read_llama_log_tail(100) or "Timed out loading model into VRAM"

                if started_ok:
                    ACTIVE_LLAMA_READY = True
                    LAST_LOAD_ERRORS.pop(node_id, None)
                    _set_model_live_flag(mid, True)
                    return True, ""

                _stop_managed_llama(clear_orphans=True)

            LAST_LOAD_ERRORS[node_id] = last_err
            return False, last_err

    if node.get("live"):
        return True, ""

    try:
        if kind == "ollama":
            payload = {"model": mid, "prompt": "", "keep_alive": "10m", "stream": False}
            req = urllib.request.Request(
                f"{base_url}/api/generate",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=60):
                return True, ""

        if kind == "lmstudio":
            subprocess.run(
                ["lms", "load", mid, "-y"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=60,
                creationflags=NO_WINDOW,
            )
            return True, ""
    except Exception as e:
        return False, str(e)[:80]
    return False, "Unknown backend"


def unload_model_from_vram(node: dict):
    if not node or node.get("demo"):
        return
    LAST_LOAD_ERRORS.pop(node.get("source_id") or node.get("id", ""), None)
    kind = node.get("kind")
    mid = node.get("model_id") or node.get("title", "")
    base_url = node.get("url", f"http://127.0.0.1:{MANAGED_LLAMA_PORT}")
    try:
        if kind == "llamacpp_router":
            with LLAMA_LOCK:
                _stop_managed_llama(clear_orphans=True)
        elif kind == "ollama":
            payload = {"model": mid, "prompt": "", "keep_alive": 0, "stream": False}
            req = urllib.request.Request(
                f"{base_url}/api/generate",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15):
                pass
        elif kind == "lmstudio":
            subprocess.run(
                ["lms", "unload", mid],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=15,
                creationflags=NO_WINDOW,
            )
    except Exception:
        pass



def force_unload_all_vram():
    with LLAMA_LOCK:
        _stop_managed_llama(clear_orphans=True)
    st = load_state()
    for n in st.get("nodes", []):
        if n.get("live") and not n.get("demo"):
            unload_model_from_vram(n)
    probe_live_models(st)

def _resolve_logic_nodes(ids: list[str] | None) -> list[dict]:
    if not ids:
        return []
    st = load_state()
    by_id = {n["id"]: n for n in st.get("nodes", []) if n.get("kind") == "logic"}
    return [by_id[i] for i in ids if i in by_id]


def _save_cursor_updates(read_nodes: list[dict]):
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


def execute_node(
    node: dict,
    prompt: str,
    role: str,
    image: str | None = None,
    next_node: dict | None = None,
    learn_mode: bool = False,
    hot_load: bool | None = None,
    read_logic_ids: list[str] | None = None,
    write_logic_ids: list[str] | None = None
) -> tuple[str, str, dict]:
    ensure_central_brain()
    cfg = load_settings()
    fast_mode = cfg.get("fast_mode", True)
    hot_load_on = cfg.get("hot_load", True) if hot_load is None else bool(hot_load)
    core_rules = get_brain_prompt(CENTRAL_BRAIN_NAME)
    brain_rules = get_brain_prompt(role)
    combined_rules = "\n\n".join(
        x for x in [core_rules, brain_rules if role.upper() != CENTRAL_BRAIN_NAME else ""] if x
    ).strip()

    if learn_mode:
        target_brain = role or CENTRAL_BRAIN_NAME
        existing_mem = get_brain_prompt(target_brain)
        sys_prefix = (
            f"You are training the '{target_brain}' Markdown knowledge brain. "
            f"Existing brain memory:\n{existing_mem}\n\n"
            "Synthesize clear, structured, reusable Markdown rules, facts, and patterns about the topic "
            "so this brain masters it for future tasks."
        ).strip()
    else:
        sys_prefix = f"Active Brain Rules ({role or CENTRAL_BRAIN_NAME}):\n{combined_rules}".strip() if combined_rules else ""

    no_think_hint = "/no_think\n" if fast_mode else ""
    read_logic_nodes = _resolve_logic_nodes(read_logic_ids)
    write_logic_nodes = _resolve_logic_nodes(write_logic_ids)
    if not learn_mode and (read_logic_nodes or write_logic_nodes):
        prompt, cursor_changed = le.apply_step_logic_pre(prompt, read_logic_nodes, write_logic_nodes)
        if cursor_changed:
            _save_cursor_updates(read_logic_nodes)

    full_prompt = f"{no_think_hint}{sys_prefix}\n\nInput:\n{prompt}".strip()

    if node.get("demo"):
        out_demo = f"[{role or CENTRAL_BRAIN_NAME}] Processed: '{prompt[:80]}'"
        if learn_mode:
            append_learned_knowledge(role or CENTRAL_BRAIN_NAME, prompt, out_demo)
        return out_demo, "", {"tok_per_sec": 0, "tokens": 0}

    lifecycle_notes = []
    kind = node.get("kind")
    mid = node.get("model_id") or node.get("title", "")
    desired_ctx = _node_context_limit(node, cfg)
    max_out_tokens = max(128, desired_ctx - min(1024, desired_ctx // 3))

    actually_live = _is_usb_model_running(mid, desired_ctx) if kind == "llamacpp_router" else bool(node.get("live"))
    if not actually_live:
        if not hot_load_on:
            return f"[Standby: Hot Load is OFF — load '{node['title']}' on Home or turn Hot Load ON]", "", {"tok_per_sec": 0, "tokens": 0}
        dropped = _unload_other_live_models(node)
        if dropped:
            lifecycle_notes.append(f"Hot-unloaded {', '.join(dropped)}")
        ok, err = load_model_into_vram(node)
        if ok:
            node["live"] = True
            lifecycle_notes.append(f"Hot-loaded {node['title']} into VRAM (-c {desired_ctx})")
        else:
            return f"[Load Error: {err}]", "", {"tok_per_sec": 0, "tokens": 0}


    model_api_id = node.get("model_id") or node["title"]
    output_text = prompt
    t0 = time.perf_counter()
    gen_tokens = 0
    tok_per_sec = 0.0

    try:
        if kind in ("openai", "lmstudio", "llamacpp_router"):
            content = (
                [{"type": "text", "text": full_prompt}, {"type": "image_url", "image_url": {"url": image}}]
                if image
                else full_prompt
            )
            payload = {
                "model": model_api_id,
                "messages": [{"role": "user", "content": content}],
                "max_tokens": max_out_tokens,
            }
            if fast_mode and kind == "llamacpp_router":
                payload["reasoning_budget"] = 0
                payload["chat_template_kwargs"] = {"enable_thinking": False}

            req = urllib.request.Request(
                f"{node['url']}/v1/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with LOCAL_OPENER.open(req, timeout=180) as r:
                res = json.loads(r.read().decode("utf-8"))
                elapsed = max(0.05, time.perf_counter() - t0)
                msg = res["choices"][0]["message"]
                raw_out = (msg.get("content") or "").strip()
                cleaned = re.sub(r"<think>.*?</think>", "", raw_out, flags=re.DOTALL).strip()
                output_text = cleaned or raw_out or (msg.get("reasoning_content") or "").strip() or "[Empty response]"

                timings = res.get("timings") or {}
                usage = res.get("usage") or {}
                gen_tokens = int(timings.get("predicted_n") or usage.get("completion_tokens") or max(1, len(output_text.split())))
                tok_per_sec = round(float(timings.get("predicted_per_second") or (gen_tokens / elapsed)), 1)

        elif kind == "ollama":
            payload = {
                "model": model_api_id,
                "prompt": full_prompt,
                "keep_alive": "10m",
                "stream": False,
                "options": {
                    "num_ctx": desired_ctx,
                    "num_predict": max_out_tokens,
                },
            }
            if image:
                raw_b64 = image.split(",", 1)[1] if "," in image else image
                payload["images"] = [raw_b64]

            req = urllib.request.Request(
                f"{node['url']}/api/generate",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with LOCAL_OPENER.open(req, timeout=180) as r:
                res = json.loads(r.read().decode("utf-8"))
                elapsed = max(0.05, time.perf_counter() - t0)
                raw_out = (res.get("response") or "").strip()
                cleaned = re.sub(r"<think>.*?</think>", "", raw_out, flags=re.DOTALL).strip()
                output_text = cleaned or raw_out or "[Empty response]"
                gen_tokens = int(res.get("eval_count") or max(1, len(output_text.split())))
                eval_dur = (res.get("eval_duration") or 0) / 1e9
                tok_per_sec = round(gen_tokens / (eval_dur if eval_dur > 0 else elapsed), 1)
    except Exception as e:
        extra = ""
        if kind == "llamacpp_router" and (ACTIVE_LLAMA_PROC is None or ACTIVE_LLAMA_PROC.poll() is not None):
            tail = _read_llama_log_tail(140)
            if tail:
                extra = f" | llama-server log: {tail}"
        output_text = f"[Error: {e}{extra}]"

    prev = MODEL_TELEMETRY.get(node["title"], {"tok_per_sec": 0, "total_tokens": 0})
    MODEL_TELEMETRY[node["title"]] = {
        "tok_per_sec": tok_per_sec,
        "total_tokens": prev["total_tokens"] + gen_tokens,
    }

    if learn_mode and not output_text.startswith("[Error:"):
        target_brain = role or CENTRAL_BRAIN_NAME
        append_learned_knowledge(target_brain, prompt, output_text)
        lifecycle_notes.append(f"Learned & saved to brains/{target_brain}.md")

    if next_node and _same_underlying_model(node, next_node):
        lifecycle_notes.append(f"Kept {node['title']} warm (next node shares model)")
    elif next_node and not _same_underlying_model(node, next_node):
        if hot_load_on:
            unload_model_from_vram(node)
            lifecycle_notes.append(f"Hot-unloaded {node['title']} (switching to {next_node.get('title')})")
        else:
            lifecycle_notes.append(f"Kept {node['title']} loaded (Hot Load OFF)")
    logic_notes = []
    if not learn_mode and not output_text.startswith("[Error:") and (read_logic_nodes or write_logic_nodes):
        actor_label = (node.get("nickname") or node.get("title") or "model").strip()
        output_text, logic_notes = le.apply_step_logic_post(
            actor_label, output_text, read_logic_nodes, write_logic_nodes
        )
        lifecycle_notes.extend(logic_notes)

    return output_text, " • ".join(lifecycle_notes), {"tok_per_sec": tok_per_sec, "tokens": gen_tokens}
    
def stream_node_sse(handler, node: dict, prompt: str, role: str, image: str | None = None, next_node: dict | None = None, learn_mode: bool = False, hot_load: bool | None = None, read_logic_ids: list[str] | None = None, write_logic_ids: list[str] | None = None):
    """Streams tokens as Server-Sent Events (SSE) so the UI types live."""
    def emit(obj: dict) -> bool:
        try:
            chunk = f"data: {json.dumps(obj, ensure_ascii=False)}\n\n".encode("utf-8")
            handler.wfile.write(chunk)
            handler.wfile.flush()
            return True
        except OSError:
            return False

    handler.send_response(200)
    handler.send_header("Content-Type", "text/event-stream; charset=utf-8")
    handler.send_header("Cache-Control", "no-cache")
    handler.end_headers()

    ensure_central_brain()
    cfg = load_settings()
    fast_mode = cfg.get("fast_mode", True)
    hot_load_on = cfg.get("hot_load", True) if hot_load is None else bool(hot_load)
    core_rules = get_brain_prompt(CENTRAL_BRAIN_NAME)
    brain_rules = get_brain_prompt(role)
    combined_rules = "\n\n".join(
        x for x in [core_rules, brain_rules if role.upper() != CENTRAL_BRAIN_NAME else ""] if x
    ).strip()

    if learn_mode:
        target_brain = role or CENTRAL_BRAIN_NAME
        existing_mem = get_brain_prompt(target_brain)
        sys_prefix = (
            f"You are training the '{target_brain}' Markdown knowledge brain. "
            f"Existing brain memory:\n{existing_mem}\n\n"
            "Synthesize clear, structured, reusable Markdown rules, facts, and patterns."
        ).strip()
    else:
        sys_prefix = f"Active Brain Rules ({role or CENTRAL_BRAIN_NAME}):\n{combined_rules}".strip() if combined_rules else ""

    no_think_hint = "/no_think\n" if fast_mode else ""
    read_logic_nodes = _resolve_logic_nodes(read_logic_ids)
    write_logic_nodes = _resolve_logic_nodes(write_logic_ids)
    if not learn_mode and (read_logic_nodes or write_logic_nodes):
        prompt, cursor_changed = le.apply_step_logic_pre(prompt, read_logic_nodes, write_logic_nodes)
        if cursor_changed:
            _save_cursor_updates(read_logic_nodes)

    full_prompt = f"{no_think_hint}{sys_prefix}\n\nInput:\n{prompt}".strip()

    if node.get("demo"):
        out_demo = f"[{role or CENTRAL_BRAIN_NAME}] Processed: '{prompt[:80]}'"
        for ch in out_demo:
            emit({"token": ch})
            time.sleep(0.01)
        emit({"done": True, "output": out_demo, "vram_note": "", "stats": {"tok_per_sec": 0, "tokens": len(out_demo.split())}})
        return


    lifecycle_notes = []
    kind = node.get("kind")
    mid = node.get("model_id") or node.get("title", "")
    desired_ctx = _node_context_limit(node, cfg)
    max_out_tokens = max(128, desired_ctx - min(1024, desired_ctx // 3))

    actually_live = _is_usb_model_running(mid, desired_ctx) if kind == "llamacpp_router" else bool(node.get("live"))
    if not actually_live:
        if not hot_load_on:
            emit({"done": True, "output": f"[Standby: Hot Load is OFF — load '{node['title']}' on Home or turn Hot Load ON]", "vram_note": "", "stats": {"tok_per_sec": 0, "tokens": 0}})
            return
        dropped = _unload_other_live_models(node)
        if dropped:
            lifecycle_notes.append(f"Hot-unloaded {', '.join(dropped)}")
        emit({"status": f"⚡ Loading {node['title']} (-c {desired_ctx})..."})
        ok, err = load_model_into_vram(node)
        if ok:
            emit({"status": f"Streaming {node['title']}..."})
            node["live"] = True
            lifecycle_notes.append(f"Hot-loaded {node['title']} into VRAM (-c {desired_ctx})")
        else:
            emit({"done": True, "output": f"[Load Error: {err}]", "vram_note": "", "stats": {"tok_per_sec": 0, "tokens": 0}})
            return

    model_api_id = node.get("model_id") or node["title"]
    t0 = time.perf_counter()
    full_out = []
    gen_tokens = 0

    try:
        if kind in ("openai", "lmstudio", "llamacpp_router"):
            content = [{"type": "text", "text": full_prompt}, {"type": "image_url", "image_url": {"url": image}}] if image else full_prompt
            payload = {
                "model": model_api_id,
                "messages": [{"role": "user", "content": content}],
                "max_tokens": max_out_tokens,
                "stream": True,
            }
            if fast_mode and kind == "llamacpp_router":
                payload["reasoning_budget"] = 0
                payload["chat_template_kwargs"] = {"enable_thinking": False}

            req = urllib.request.Request(
                f"{node['url']}/v1/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with LOCAL_OPENER.open(req, timeout=180) as r:
                for raw_line in r:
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
                        if tok:
                            full_out.append(tok)
                            gen_tokens += 1
                            emit({"token": tok})
                    except Exception:
                        pass

        elif kind == "ollama":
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
            with LOCAL_OPENER.open(req, timeout=180) as r:
                for raw_line in r:
                    line = raw_line.decode("utf-8", errors="ignore").strip()
                    if not line:
                        continue
                    try:
                        chunk = json.loads(line)
                        tok = chunk.get("response") or ""
                        if tok:
                            full_out.append(tok)
                            gen_tokens += 1
                            emit({"token": tok})
                    except Exception:
                        pass
    except Exception as e:
        err_txt = f"\n[Error: {e}]"
        full_out.append(err_txt)
        emit({"token": err_txt})

    elapsed = max(0.05, time.perf_counter() - t0)
    output_text = re.sub(r"<think>.*?</think>", "", "".join(full_out), flags=re.DOTALL).strip() or "[Empty response]"
    tok_per_sec = round(gen_tokens / elapsed, 1)

    prev = MODEL_TELEMETRY.get(node["title"], {"tok_per_sec": 0, "total_tokens": 0})
    MODEL_TELEMETRY[node["title"]] = {"tok_per_sec": tok_per_sec, "total_tokens": prev["total_tokens"] + gen_tokens}

    if learn_mode and not output_text.startswith("[Error:"):
        target_brain = role or CENTRAL_BRAIN_NAME
        append_learned_knowledge(target_brain, prompt, output_text)
        lifecycle_notes.append(f"Learned & saved to brains/{target_brain}.md")

    if next_node and _same_underlying_model(node, next_node):
        lifecycle_notes.append(f"Kept {node['title']} warm (next node shares model)")
    elif next_node and not _same_underlying_model(node, next_node):
        if hot_load_on:
            unload_model_from_vram(node)
            lifecycle_notes.append(f"Hot-unloaded {node['title']} (switching to {next_node.get('title')})")
        else:
            lifecycle_notes.append(f"Kept {node['title']} loaded (Hot Load OFF)")
            
    logic_notes = []
    if not learn_mode and not output_text.startswith("[Error:") and (read_logic_nodes or write_logic_nodes):
        actor_label = (node.get("nickname") or node.get("title") or "model").strip()
        output_text, logic_notes = le.apply_step_logic_post(
            actor_label, output_text, read_logic_nodes, write_logic_nodes
        )
        lifecycle_notes.extend(logic_notes)


    emit({"done": True, "output": output_text, "vram_note": " • ".join(lifecycle_notes), "stats": {"tok_per_sec": tok_per_sec, "tokens": gen_tokens}})




def _resolve_download_dir(target: str) -> str:
    if target == "usb":
        return OUTPUTS_DIR
    home = os.path.expanduser("~")
    od_dl = os.path.join(home, "OneDrive", "Downloads")
    std_dl = os.path.join(home, "Downloads")
    return od_dl if (os.path.isdir(od_dl) and not os.path.isdir(std_dl)) else std_dl


def _merge_client_state(incoming: dict) -> dict:
    current = load_state()
    srv_by_id = {n["id"]: n for n in current.get("nodes", [])}
    srv_by_source = {}
    for n in current.get("nodes", []):
        src_key = n.get("source_id") or n["id"]
        if src_key not in srv_by_source:
            srv_by_source[src_key] = n

    merged_nodes = []
    for cn in incoming.get("nodes", []):
        nid = cn.get("id")
        if cn.get("demo") or cn.get("kind") == "logic":
            merged_nodes.append(cn)
        elif nid in srv_by_id:
            sn = dict(srv_by_id[nid])
            for field in ("x", "y", "is_clone", "clone_label", "source_id", "brain", "nickname", "context_limit"):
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




def _sync_brain_bindings(old_name: str, new_name: str = ""):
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


def _safe_layout_name(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_\- ]+", "", (name or "")).strip()
    return clean or f"layout_{int(time.time())}"


def list_layouts() -> list[dict]:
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


def save_layout(name: str) -> dict:
    clean = _safe_layout_name(name)
    st = load_state()
    _write_json_atomic(os.path.join(LAYOUTS_DIR, f"{clean}.json"), st)
    return {"name": clean}


def apply_layout(name: str) -> tuple[bool, dict, list[str]]:
    clean = _safe_layout_name(name)
    fpath = os.path.join(LAYOUTS_DIR, f"{clean}.json")
    if not os.path.exists(fpath):
        return False, load_state(), ["Layout file not found"]
    with open(fpath, "r", encoding="utf-8") as f:
        saved = json.load(f)

    saved_nodes = saved.get("nodes") or []
    saved_edges = saved.get("edges") or []

    # Demo layouts restore verbatim
    if saved_nodes and all(n.get("demo") for n in saved_nodes):
        save_state({"nodes": saved_nodes, "edges": saved_edges})
        return True, load_state(), []

    # Real layouts reconcile against currently available models (including clones)
    live_state = probe_live_models(load_state())
    base_templates = {}
    by_title = {}
    for n in live_state.get("nodes", []):
        src = n.get("source_id") or n["id"]
        if src not in base_templates:
            base_templates[src] = dict(n)
            by_title[n.get("title", "")] = dict(n)

    restored_nodes = []
    used_sources = set()
    id_map = {}
    missing = []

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
        _normalize_node_brain(sn)
        node_copy["brain"] = sn.get("brain") or ""
        node_copy["nickname"] = sn.get("nickname") or ""
        node_copy["context_limit"] = sn.get("context_limit")
        node_copy.pop("paths", None)
        used_sources.add(node_copy["source_id"])
        id_map[sn["id"]] = node_copy["id"]
        restored_nodes.append(node_copy)

    # Keep any other live models not in the preset as unlinked standby/live cards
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



def _usb_free_gb() -> float:
    try:
        return round(shutil.disk_usage(MODELS_DIR).free / (1024 ** 3), 2)
    except Exception:
        return 0.0


def search_hf_gguf(query: str) -> list[dict]:
    q = urllib.parse.quote((query or "").strip())
    url = f"https://huggingface.co/api/models?search={q}&filter=gguf&sort=downloads&direction=-1&limit=18"
    req = urllib.request.Request(url, headers={"User-Agent": "ORDIX-Local/1.0"})
    with urllib.request.urlopen(req, timeout=12) as r:
        items = json.loads(r.read().decode("utf-8"))
    results = []
    for m in items:
        repo_id = m.get("id") or m.get("modelId")
        if not repo_id:
            continue
        results.append({
            "id": repo_id,
            "downloads": int(m.get("downloads") or 0),
            "likes": int(m.get("likes") or 0),
        })
    return results


def list_hf_gguf_files(repo_id: str) -> list[dict]:
    safe_repo = "/".join(urllib.parse.quote(p, safe="") for p in repo_id.strip("/").split("/"))
    url = f"https://huggingface.co/api/models/{safe_repo}/tree/main?recursive=true"
    req = urllib.request.Request(url, headers={"User-Agent": "ORDIX-Local/1.0"})
    with urllib.request.urlopen(req, timeout=12) as r:
        items = json.loads(r.read().decode("utf-8"))
    files = []
    for f in items:
        if f.get("type") != "file":
            continue
        fpath = f.get("path") or ""
        if not fpath.lower().endswith(".gguf"):
            continue
        size_bytes = int((f.get("lfs") or {}).get("size") or f.get("size") or 0)
        dl_url = f"https://huggingface.co/{safe_repo}/resolve/main/{urllib.parse.quote(fpath, safe='/')}?download=true"
        files.append({
            "name": os.path.basename(fpath),
            "path": fpath,
            "size_bytes": size_bytes,
            "size_gb": round(size_bytes / (1024 ** 3), 2) if size_bytes else 0.0,
            "url": dl_url,
        })
    files.sort(key=lambda x: x["size_bytes"] or 10**12)
    return files


def start_model_download(url: str, filename: str = "") -> dict:
    url = (url or "").strip()
    if not re.match(r"^https?://", url, re.IGNORECASE):
        raise ValueError("URL must start with http:// or https://")

    raw_name = (filename or "").strip() or os.path.basename(urllib.parse.urlsplit(url).path)
    raw_name = urllib.parse.unquote(raw_name)
    safe_name = re.sub(r"[^A-Za-z0-9._\-]+", "_", raw_name).strip("._") or f"model_{int(time.time())}.gguf"
    if not safe_name.lower().endswith(".gguf"):
        safe_name += ".gguf"

    final_path = os.path.join(MODELS_DIR, safe_name)
    part_path = final_path + ".part"
    job_id = f"dl_{int(time.time() * 1000)}"

    job = {
        "id": job_id,
        "filename": safe_name,
        "url": url,
        "status": "downloading",
        "downloaded": 0,
        "total": 0,
        "pct": 0.0,
        "speed_mb": 0.0,
        "error": "",
        "cancel": False,
    }
    with DOWNLOAD_LOCK:
        DOWNLOAD_JOBS[job_id] = job

    def _worker():
        try:
            existing_bytes = os.path.getsize(part_path) if os.path.exists(part_path) else 0
            headers = {"User-Agent": "ORDIX-Local/1.0"}
            if existing_bytes > 0:
                headers["Range"] = f"bytes={existing_bytes}-"

            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                status_code = getattr(resp, "status", 200)
                is_resume = (status_code == 206 and existing_bytes > 0)
                cl = resp.headers.get("Content-Length")
                content_len = int(cl) if (cl and cl.isdigit()) else 0
                total = (existing_bytes + content_len) if is_resume else content_len
                downloaded = existing_bytes if is_resume else 0
                mode = "ab" if is_resume else "wb"

                with DOWNLOAD_LOCK:
                    job["total"] = total
                    job["downloaded"] = downloaded

                t0 = time.perf_counter()
                session_bytes = 0
                with open(part_path, mode) as out_f:
                    while True:
                        with DOWNLOAD_LOCK:
                            if job["cancel"]:
                                job["status"] = "cancelled"
                                break
                        chunk = resp.read(512 * 1024)
                        if not chunk:
                            break
                        out_f.write(chunk)
                        downloaded += len(chunk)
                        session_bytes += len(chunk)
                        elapsed = max(0.05, time.perf_counter() - t0)
                        with DOWNLOAD_LOCK:
                            job["downloaded"] = downloaded
                            job["speed_mb"] = round((session_bytes / (1024 * 1024)) / elapsed, 2)
                            job["pct"] = round((downloaded / total) * 100, 1) if total > 0 else 0.0

                with DOWNLOAD_LOCK:
                    was_cancelled = job["cancel"]
                if was_cancelled:
                    if os.path.exists(part_path):
                        os.remove(part_path)
                    return

            os.replace(part_path, final_path)
            with DOWNLOAD_LOCK:
                job["status"] = "done"
                job["pct"] = 100.0
            probe_live_models(load_state())
        except Exception as e:
            with DOWNLOAD_LOCK:
                job["status"] = "error"
                job["error"] = str(e)[:140]

    threading.Thread(target=_worker, daemon=True).start()
    return job


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)
        static_routes = {
            "/config": CONFIG_HTML,
            "/chat": CHAT_HTML,
            "/brains": BRAINS_HTML,
            "/settings": SETTINGS_HTML,
            "/md_editor": MD_EDITOR_HTML,
        }
        if path in static_routes:
            self._send_html(static_routes[path])
        elif path == "/api/brains":
            self._send_json({"brains": list_brains()})
        elif path == "/api/settings":
            self._send_json({"settings": load_settings(), "telemetry": MODEL_TELEMETRY})
        elif path == "/api/chats":
            self._send_json({"chats": CHAT_STORE.list_chats()})
        elif path.startswith("/api/chats/"):
            cid = urllib.parse.unquote(path.split("/api/chats/", 1)[1])
            self._send_json({"chat": CHAT_STORE.load_chat(cid)})
        elif path == "/api/scan":
            self._send_json({"state": load_state(), "gpu": CACHED_GPU})
        elif path == "/api/layouts":
            self._send_json({"layouts": list_layouts()})
        elif path == "/api/models/search":
            q = (qs.get("q") or [""])[0]
            try:
                self._send_json({"ok": True, "models": search_hf_gguf(q), "free_gb": _usb_free_gb()})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)[:120], "models": [], "free_gb": _usb_free_gb()})
        elif path == "/api/models/files":
            repo = (qs.get("repo") or [""])[0]
            try:
                self._send_json({"ok": True, "files": list_hf_gguf_files(repo), "free_gb": _usb_free_gb()})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)[:120], "files": []})
        elif path == "/api/models/downloads":
            with DOWNLOAD_LOCK:
                jobs = [{k: v for k, v in j.items() if k != "cancel"} for j in DOWNLOAD_JOBS.values()]
            jobs.sort(key=lambda x: x["id"], reverse=True)
            self._send_json({"jobs": jobs, "free_gb": _usb_free_gb()})
        elif path == "/api/logic/catalog":
            self._send_json({"ok": True, "nodes": le.load_plugin_nodes()})
        elif path == "/api/logic/state":
            ltype = (qs.get("type") or ["log"])[0]
            sid = (qs.get("store_id") or [""])[0]
            nid = (qs.get("node_id") or [""])[0]
            st = load_state()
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

        else:
            self._send_html(HOME_HTML)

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
            merged = _merge_client_state(body)
            save_state(merged)
            self._send_json({"ok": True, "state": merged})

        elif path == "/api/settings":
            old_cfg = load_settings()
            save_settings(body)
            if ACTIVE_LLAMA_MODEL:
                active_name = os.path.basename(ACTIVE_LLAMA_MODEL)
                old_ctx = int((old_cfg.get("context_limits") or {}).get(active_name, 8192))
                new_ctx = int((load_settings().get("context_limits") or {}).get(active_name, 8192))
                if new_ctx != old_ctx:
                    st = load_state()
                    target_node = next((n for n in st.get("nodes", []) if n.get("title") == active_name), None)
                    if target_node:
                        load_model_into_vram(target_node)
                        probe_live_models(st)
            self._send_json({"ok": True, "settings": load_settings()})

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
            out_dir = _resolve_download_dir(body.get("target", "downloads"))
            os.makedirs(out_dir, exist_ok=True)
            safe_name = os.path.basename(body.get("filename") or "ordix_code.txt")
            fpath = os.path.join(out_dir, safe_name)
            _write_text_atomic(fpath, body.get("content") or "")
            self._send_json({"ok": True, "path": fpath})

        elif path == "/api/demo":
            save_state(default_demo_state())
            self._send_json({"ok": True})

        elif path == "/api/brains":
            action = body.get("action")
            if action == "save":
                old_name = (body.get("old_name") or "").strip()
                new_name = (body.get("name") or "").strip()
                content = body.get("content", "")
                if old_name and old_name.upper() == CENTRAL_BRAIN_NAME:
                    new_name = CENTRAL_BRAIN_NAME
                elif new_name.upper() == CENTRAL_BRAIN_NAME and (not old_name or old_name.upper() != CENTRAL_BRAIN_NAME):
                    new_name = "ORDIX_Custom"

                new_fname = _safe_brain_filename(new_name)
                new_clean = new_fname[:-3]
                new_path = os.path.join(BRAINS_DIR, new_fname)

                if old_name and old_name.lower() != new_clean.lower() and os.path.exists(new_path):
                    self._send_json({"ok": False, "error": f"Brain '{new_clean}' already exists"}, status=409)
                    return

                if old_name and old_name != new_clean and old_name.upper() != CENTRAL_BRAIN_NAME:
                    old_path = os.path.join(BRAINS_DIR, _safe_brain_filename(old_name))
                    if os.path.exists(old_path):
                        os.remove(old_path)
                    _sync_brain_bindings(old_name, new_clean)

                _write_text_atomic(new_path, content)
            elif action == "delete":
                target_name = (body.get("name") or "").strip()
                if target_name.upper() != CENTRAL_BRAIN_NAME:
                    target = os.path.join(BRAINS_DIR, _safe_brain_filename(target_name))
                    if os.path.exists(target):
                        os.remove(target)
                    _sync_brain_bindings(target_name, "")
            elif action == "open":
                open_local_brain_file(body.get("name", CENTRAL_BRAIN_NAME))
            self._send_json({"ok": True, "brains": list_brains()})

        elif path == "/api/model/toggle":
            node = body.get("node", {})
            key = node.get("source_id") or node.get("id", "")
            mid = node.get("model_id") or node.get("title", "")
            
            if node.get("kind") == "llamacpp_router":
                proc = ACTIVE_LLAMA_PROC
                is_actually_live = (
                    ACTIVE_LLAMA_READY
                    and proc is not None
                    and proc.poll() is None
                    and ACTIVE_LLAMA_MODEL == mid
                )
            else:
                st_now = load_state()
                srv_node = next((n for n in st_now.get("nodes", []) if n["id"] == node.get("id")), node)
                is_actually_live = bool(srv_node.get("live"))

            action = "unloading" if is_actually_live else "loading"
            LOADING_STATES[key] = action
            if mid:
                LOADING_STATES[mid] = action

            def _toggle_worker(target_node, do_unload, k, m):
                try:
                    if do_unload:
                        unload_model_from_vram(target_node)
                    else:
                        load_model_into_vram(target_node)
                finally:
                    LOADING_STATES.pop(k, None)
                    if m:
                        LOADING_STATES.pop(m, None)
                    try:
                        probe_live_models()
                    except Exception:
                        pass

            threading.Thread(
                target=_toggle_worker,
                args=(dict(node), is_actually_live, key, mid),
                daemon=True,
            ).start()

            st = load_state()
            for n in st.get("nodes", []):
                if (n.get("source_id") or n.get("id")) == key:
                    n["sub"] = "Unloading..." if is_actually_live else "Loading into VRAM..."
            self._send_json({"ok": True, "error": "", "state": st})

        elif path == "/api/model/force_unload":
            if body.get("all"):
                force_unload_all_vram()
            else:
                unload_model_from_vram(body.get("node", {}))
            st = probe_live_models(load_state())
            self._send_json({"ok": True, "state": st})

        elif path == "/api/exec":
            out, vram_note, stats = execute_node(
                body.get("node", {}),
                body.get("prompt", ""),
                body.get("role", ""),
                body.get("image"),
                body.get("next_node"),
                bool(body.get("learn_mode", False)),
                body.get("hot_load"),
                body.get("read_logic_ids"),
                body.get("write_logic_ids"),
            )
            self._send_json({"output": out, "vram_note": vram_note, "stats": stats})
        elif path == "/api/exec_stream":
            stream_node_sse(
                self,
                body.get("node", {}),
                body.get("prompt", ""),
                body.get("role", ""),
                body.get("image"),
                body.get("next_node"),
                bool(body.get("learn_mode", False)),
                body.get("hot_load"),
                body.get("read_logic_ids"),
                body.get("write_logic_ids"),
            )

        elif path == "/api/layouts":
            action = body.get("action")
            name = (body.get("name") or "").strip()
            if action == "save":
                saved = save_layout(name)
                self._send_json({"ok": True, "saved": saved, "layouts": list_layouts()})
            elif action == "load":
                ok, st, missing = apply_layout(name)
                self._send_json({"ok": ok, "state": st, "missing": missing, "layouts": list_layouts()})
            elif action == "delete":
                fpath = os.path.join(LAYOUTS_DIR, f"{_safe_layout_name(name)}.json")
                if os.path.exists(fpath):
                    os.remove(fpath)
                self._send_json({"ok": True, "layouts": list_layouts()})
            else:
                self._send_json({"ok": False, "error": "Unknown layout action"}, status=400)

        elif path == "/api/models/download":
            try:
                job = start_model_download(body.get("url", ""), body.get("filename", ""))
                self._send_json({"ok": True, "job": {k: v for k, v in job.items() if k != "cancel"}})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)}, status=400)

        elif path == "/api/models/download_cancel":
            jid = body.get("id", "")
            with DOWNLOAD_LOCK:
                if jid in DOWNLOAD_JOBS:
                    DOWNLOAD_JOBS[jid]["cancel"] = True
            self._send_json({"ok": True})
            
        elif path == "/api/logic/spawn":
            st = load_state()
            clone_id = body.get("clone_from_id")
            src = next((n for n in st["nodes"] if n["id"] == clone_id), None) if clone_id else None
            x = int(body.get("x") or ((src["x"] + 255) if src else 180))
            y = int(body.get("y") or ((src["y"] + 24) if src else 140))
            node = le.create_logic_node(body.get("logic_type", "log"), x=x, y=y, clone_from=src)
            st["nodes"].append(node)
            save_state(st)
            self._send_json({"ok": True, "node": node, "state": st})

        elif path == "/api/logic/update":
            st = load_state()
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
                for k in ("prompt", "persistent", "overwrite", "require_all_ticked"):
                    if k in body:
                        cfg[k] = body[k]
                if "window" in body and isinstance(body["window"], dict):
                    cfg.setdefault("window", {}).update(body["window"])
                if "nickname" in body:
                    node["nickname"] = str(body["nickname"]).strip()
                # Sync shared persistent toggle across clones sharing store_id
                if "persistent" in body:
                    for other in st["nodes"]:
                        if other.get("kind") == "logic" and (other.get("config") or {}).get("store_id") == sid:
                            other["config"]["persistent"] = body["persistent"]
                save_state(st)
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

        elif path == "/api/logic/plan":
            st = load_state()
            if body.get("reset", True):
                le.prepare_run_stores(st)
            plan = le.build_execution_plan(st)
            self._send_json({"ok": True, "plan": plan})

        else:
            self._send_json({"ok": False, "error": "Unknown endpoint"}, status=404)

    def _send_html(self, html: str, status: int = 200):
        data = html.encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError, OSError):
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
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError, OSError):
            pass

    def log_message(self, *_):
        pass


def start_ui():
    try:
        _crash_f = open(CRASH_LOG_FILE, "a", encoding="utf-8")
        faulthandler.enable(_crash_f)
        def _log_exc(exc_type, exc_val, exc_tb):
            with open(CRASH_LOG_FILE, "a", encoding="utf-8") as cf:
                cf.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} ---\n")
                traceback.print_exception(exc_type, exc_val, exc_tb, file=cf)
        sys.excepthook = _log_exc
        threading.excepthook = lambda args: _log_exc(args.exc_type, args.exc_value, args.exc_traceback)
    except Exception:
        pass
    ensure_central_brain()
    CHAT_STORE.archive_old_chats()
    load_settings()
    load_state()
    threading.Thread(target=_background_scanner, daemon=True).start()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()

    webview.create_window(
        title="ORDIX",
        url=f"http://127.0.0.1:{PORT}/",
        width=1280,
        height=800,
        min_size=(860, 560),
        resizable=True,
        background_color="#121316",
    )
    webview.start()
    _stop_managed_llama(clear_orphans=True)
    server.shutdown()

