"""
ORDIX Model Discovery, GPU Telemetry & VRAM Lifecycle Manager (v1.3)
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import http.client
import json
import os
import socket
import subprocess
import threading
import time
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from . import paths as P

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
BASE_PORTS = {8089, 9931, P.MANAGED_LLAMA_PORT, 8080, 8000, 1234, 11434, 1337, 5000, 5001, 7860}

LLAMA_LOCK = threading.Lock()
LOCAL_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

CACHED_GPU = "Scanning GPU..."
MODEL_TELEMETRY: Dict[str, Dict[str, Any]] = {}

ACTIVE_LLAMA_PROC: Optional[subprocess.Popen] = None
ACTIVE_LLAMA_MODEL: Optional[str] = None
ACTIVE_LLAMA_CTX = 8192
ACTIVE_LLAMA_READY = False
LAST_LOAD_ERRORS: Dict[str, str] = {}
LOADING_STATES: Dict[str, str] = {}
LAST_DISCOVERED: Dict[str, Dict[str, Any]] = {}

_CACHED_LLAMA_CANDIDATES: Optional[List[str]] = None
_CACHED_LLAMA_FLAGS: Dict[str, List[str]] = {}


def model_key(node: Optional[Dict[str, Any]]) -> str:
    if not node:
        return ""
    if node.get("source_id"):
        return str(node["source_id"])
    return f"{node.get('url', '')}::{node.get('model_id') or node.get('title', '')}"


def same_underlying_model(a: Optional[Dict[str, Any]], b: Optional[Dict[str, Any]]) -> bool:
    return bool(a and b and model_key(a) == model_key(b))


def _is_port_open(port: int, host: str = "127.0.0.1", timeout: float = 0.08) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def read_llama_log_tail(max_chars: int = 160) -> str:
    if not os.path.exists(P.LLAMA_LOG_FILE):
        return ""
    try:
        with open(P.LLAMA_LOG_FILE, "r", encoding="utf-8", errors="ignore") as f:
            lines = [ln.strip() for ln in f.read().splitlines() if ln.strip()]
        return lines[-1][:max_chars] if lines else ""
    except Exception:
        return ""


def get_listening_ports() -> List[int]:
    cfg = P.load_settings()
    configured_ports = {
        int(p)
        for plist in cfg.get("provider_ports", {}).values()
        for p in plist
        if str(p).isdigit()
    }
    allowed_ports = (BASE_PORTS | configured_ports) - {P.PORT}
    active = set(configured_ports) - {P.PORT}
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


def build_llama_cmd(llama_bin: str, mid: str, desired_ctx: int) -> List[str]:
    if llama_bin not in _CACHED_LLAMA_FLAGS:
        help_txt = ""
        try:
            help_txt = subprocess.check_output(
                [llama_bin, "--help"],
                stderr=subprocess.STDOUT,
                text=True,
                timeout=3.0,
                creationflags=NO_WINDOW,
            )
        except Exception as e:
            help_txt = getattr(e, "output", "") or ""
        extra: List[str] = []
        if "--jinja" in help_txt:
            extra.append("--jinja")
        if "-fa" in help_txt or "--flash-attn" in help_txt:
            if "on|off|auto" in help_txt or "on/off/auto" in help_txt:
                extra.extend(["-fa", "on"])
            else:
                extra.append("-fa")
        _CACHED_LLAMA_FLAGS[llama_bin] = extra

    return [
        llama_bin,
        "-m", mid,
        "--host", "127.0.0.1",
        "--port", str(P.MANAGED_LLAMA_PORT),
        "-ngl", "99",
        *_CACHED_LLAMA_FLAGS[llama_bin],
        "-c", str(desired_ctx),
        "-np", "1",
        "--no-warmup",
    ]


def _get_llama_candidates() -> List[str]:
    global _CACHED_LLAMA_CANDIDATES
    if _CACHED_LLAMA_CANDIDATES is not None:
        return list(_CACHED_LLAMA_CANDIDATES)
    env_bin = os.environ.get("ORDIX_LLAMA_SERVER", "").strip()
    cuda_bin = os.path.join(P.BASE_DIR, "tools", "llama-cuda", "llama-server.exe")
    vulkan_bin = os.path.join(P.BASE_DIR, "tools", "llama-vulkan", "llama-server.exe")

    has_nvidia = False
    try:
        subprocess.check_output(["nvidia-smi"], stderr=subprocess.DEVNULL, timeout=1.0, creationflags=NO_WINDOW)
        has_nvidia = True
    except Exception:
        pass

    ordered = [env_bin, cuda_bin, vulkan_bin] if has_nvidia else [env_bin, vulkan_bin, cuda_bin]
    _CACHED_LLAMA_CANDIDATES = [p for p in ordered if p and os.path.exists(p)]
    return list(_CACHED_LLAMA_CANDIDATES)


def _kill_port_owner(port: int) -> None:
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
            time.sleep(0.4)
    except Exception:
        pass


def _open_llama_log():
    for _ in range(4):
        try:
            return open(P.LLAMA_LOG_FILE, "wb")
        except PermissionError:
            time.sleep(0.25)
    try:
        return open(P.LLAMA_LOG_FILE, "ab")
    except Exception:
        return None


def stop_managed_llama(clear_orphans: bool = False) -> None:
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
        P.set_model_live_flag(prev_model, False, model_key)

    if clear_orphans and _is_port_open(P.MANAGED_LLAMA_PORT, timeout=0.08):
        _kill_port_owner(P.MANAGED_LLAMA_PORT)


def _scan_usb_models() -> List[Dict[str, Any]]:
    if not os.path.isdir(P.MODELS_DIR):
        return []
    found = []
    for root, _, files in os.walk(P.MODELS_DIR):
        for fname in sorted(files):
            lower = fname.lower()
            if not lower.endswith(".gguf") or lower.startswith("mmproj") or lower.endswith(".part"):
                continue
            full_path = os.path.abspath(os.path.join(root, fname))
            rel_path = os.path.relpath(full_path, P.MODELS_DIR).replace("\\", "/")
            size_gb = round(os.path.getsize(full_path) / (1024 ** 3), 2)
            uid = f"http://127.0.0.1:{P.MANAGED_LLAMA_PORT}::{rel_path}"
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
                "url": f"http://127.0.0.1:{P.MANAGED_LLAMA_PORT}",
                "kind": "llamacpp_router",
                "live": is_live,
                "sub": sub,
            })
    return found


def _fetch_json(url: str, timeout: float) -> Any:
    try:
        with LOCAL_OPENER.open(url, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None


def _probe_single_target(target: Tuple[int, str, bool]) -> List[Dict[str, Any]]:
    port, host, is_remote = target
    if not is_remote and port == P.MANAGED_LLAMA_PORT:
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


def probe_live_models() -> Dict[str, Any]:
    global LAST_DISCOVERED
    ports = get_listening_ports()
    targets = [(p, h, False) for p in ports for h in ("127.0.0.1", "[::1]")]

    cfg = P.load_settings()
    for ep in cfg.get("remote_endpoints", []):
        if ":" in ep:
            rhost, rport = ep.rsplit(":", 1)
            if rport.isdigit():
                targets.append((int(rport), rhost.strip(), True))

    discovered: Dict[str, Dict[str, Any]] = {}
    if targets:
        with ThreadPoolExecutor(max_workers=min(16, len(targets))) as pool:
            for batch in pool.map(_probe_single_target, targets):
                for m in batch:
                    uid = m["uid"]
                    if uid not in discovered or m["live"]:
                        discovered[uid] = m

    for usb_m in _scan_usb_models():
        discovered[usb_m["uid"]] = usb_m

    LAST_DISCOVERED = dict(discovered)
    return P.merge_discovered_models(discovered)


def list_available_models(refresh: bool = False) -> List[Dict[str, Any]]:
    if refresh or not LAST_DISCOVERED:
        probe_live_models()
    items = list(LAST_DISCOVERED.values())
    items.sort(key=lambda m: (0 if m.get("live") else 1, (m.get("mid") or "").lower()))
    return items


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


def start_background_scanner() -> None:
    def _loop() -> None:
        global CACHED_GPU
        while True:
            try:
                CACHED_GPU = get_gpu_stats()
                probe_live_models()
            except Exception:
                pass
            time.sleep(3.0)

    threading.Thread(target=_loop, daemon=True).start()


def is_usb_model_running(mid: str, desired_ctx: int) -> bool:
    return (
        ACTIVE_LLAMA_READY
        and ACTIVE_LLAMA_PROC is not None
        and ACTIVE_LLAMA_PROC.poll() is None
        and ACTIVE_LLAMA_MODEL == mid
        and ACTIVE_LLAMA_CTX == desired_ctx
    )


def load_model_into_vram(node: Dict[str, Any]) -> Tuple[bool, str]:
    global ACTIVE_LLAMA_PROC, ACTIVE_LLAMA_MODEL, ACTIVE_LLAMA_CTX, ACTIVE_LLAMA_READY
    cfg = P.load_settings()
    desired_ctx = P.node_context_limit(node, cfg)

    if node.get("demo"):
        return True, ""

    kind = node.get("kind")
    node_id = node.get("source_id") or node.get("id", "")
    mid = node.get("model_id") or node.get("title", "")
    base_url = node.get("url", f"http://127.0.0.1:{P.MANAGED_LLAMA_PORT}")

    if kind == "llamacpp_router":
        with LLAMA_LOCK:
            if is_usb_model_running(mid, desired_ctx):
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
                stop_managed_llama(clear_orphans=True)
                ACTIVE_LLAMA_CTX = desired_ctx
                ACTIVE_LLAMA_READY = False
                cmd = build_llama_cmd(llama_bin, mid, desired_ctx)

                log_f = _open_llama_log()
                try:
                    ACTIVE_LLAMA_PROC = subprocess.Popen(
                        cmd,
                        stdin=subprocess.DEVNULL,
                        stdout=log_f if log_f else subprocess.DEVNULL,
                        stderr=subprocess.STDOUT,
                        cwd=os.path.dirname(llama_bin),
                        creationflags=NO_WINDOW,
                    )
                    ACTIVE_LLAMA_MODEL = mid
                except Exception as e:
                    last_err = f"Spawn failed: {str(e)[:80]}"
                    stop_managed_llama()
                    continue
                finally:
                    if log_f:
                        log_f.close()

                started_ok = False
                deadline = time.monotonic() + 120.0
                while time.monotonic() < deadline:
                    proc = ACTIVE_LLAMA_PROC
                    if proc is None or proc.poll() is not None:
                        last_err = read_llama_log_tail(120) or f"{os.path.basename(os.path.dirname(llama_bin))} exited early"
                        break
                    conn = None
                    try:
                        conn = http.client.HTTPConnection("127.0.0.1", P.MANAGED_LLAMA_PORT, timeout=0.5)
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
                    time.sleep(0.25)
                else:
                    last_err = read_llama_log_tail(120) or "Timed out loading model into VRAM (120s)"

                if started_ok:
                    ACTIVE_LLAMA_READY = True
                    LAST_LOAD_ERRORS.pop(node_id, None)
                    P.set_model_live_flag(mid, True, model_key)
                    return True, ""

                stop_managed_llama(clear_orphans=True)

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
            with LOCAL_OPENER.open(req, timeout=60):
                return True, ""

        if kind == "lmstudio":
            res = subprocess.run(
                ["lms", "load", mid, "-y"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                timeout=60,
                creationflags=NO_WINDOW,
            )
            if res.returncode != 0:
                return False, (res.stderr or "lms load failed")[:80]
            return True, ""
    except Exception as e:
        return False, str(e)[:80]
    return False, "Unknown backend"


def unload_model_from_vram(node: Optional[Dict[str, Any]]) -> None:
    if not node or node.get("demo"):
        return
    LAST_LOAD_ERRORS.pop(node.get("source_id") or node.get("id", ""), None)
    kind = node.get("kind")
    mid = node.get("model_id") or node.get("title", "")
    base_url = node.get("url", f"http://127.0.0.1:{P.MANAGED_LLAMA_PORT}")
    try:
        if kind == "llamacpp_router":
            with LLAMA_LOCK:
                stop_managed_llama(clear_orphans=True)
        elif kind == "ollama":
            payload = {"model": mid, "prompt": "", "keep_alive": 0, "stream": False}
            req = urllib.request.Request(
                f"{base_url}/api/generate",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with LOCAL_OPENER.open(req, timeout=15):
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


def unload_other_live_models(current_node: Dict[str, Any]) -> List[str]:
    unloaded = []
    seen_keys = set()
    st = P.load_state()
    for other in st.get("nodes", []):
        if other.get("demo") or other.get("kind") == "logic" or not other.get("live"):
            continue
        if same_underlying_model(other, current_node):
            continue
        key = model_key(other)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        unload_model_from_vram(other)
        unloaded.append(other.get("title") or key)
    return unloaded


def force_unload_all_vram() -> Dict[str, Any]:
    with LLAMA_LOCK:
        stop_managed_llama(clear_orphans=True)
    st = P.load_state()
    for n in st.get("nodes", []):
        if n.get("live") and not n.get("demo"):
            unload_model_from_vram(n)
    return probe_live_models()


def toggle_model_async(node: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    key = node.get("source_id") or node.get("id", "")
    mid = node.get("model_id") or node.get("title", "")

    if key in LOADING_STATES or (mid and mid in LOADING_STATES):
        return "Already busy", P.load_state()

    if node.get("kind") == "llamacpp_router":
        proc = ACTIVE_LLAMA_PROC
        is_actually_live = (
            ACTIVE_LLAMA_READY
            and proc is not None
            and proc.poll() is None
            and ACTIVE_LLAMA_MODEL == mid
        )
    else:
        st_now = P.load_state()
        srv_node = next((n for n in st_now.get("nodes", []) if n["id"] == node.get("id")), node)
        is_actually_live = bool(srv_node.get("live"))

    action = "unloading" if is_actually_live else "loading"
    LOADING_STATES[key] = action
    if mid:
        LOADING_STATES[mid] = action

    def _worker() -> None:
        try:
            if is_actually_live:
                unload_model_from_vram(node)
            else:
                load_model_into_vram(node)
        finally:
            LOADING_STATES.pop(key, None)
            if mid:
                LOADING_STATES.pop(mid, None)
            try:
                probe_live_models()
            except Exception:
                pass

    threading.Thread(target=_worker, daemon=True).start()

    st = P.load_state()
    for n in st.get("nodes", []):
        if (n.get("source_id") or n.get("id")) == key:
            n["sub"] = "Unloading..." if is_actually_live else "Loading into VRAM..."
    return "", st


def reload_active_if_ctx_changed(old_cfg: Dict[str, Any], new_cfg: Dict[str, Any]) -> None:
    if not ACTIVE_LLAMA_MODEL:
        return
    active_name = os.path.basename(ACTIVE_LLAMA_MODEL)
    old_ctx = int((old_cfg.get("context_limits") or {}).get(active_name, 8192))
    new_ctx = int((new_cfg.get("context_limits") or {}).get(active_name, 8192))
    if new_ctx == old_ctx:
        return

    def _reload() -> None:
        st = P.load_state()
        target_node = next((n for n in st.get("nodes", []) if n.get("title") == active_name), None)
        if target_node:
            load_model_into_vram(target_node)
            probe_live_models()

    threading.Thread(target=_reload, daemon=True).start()
