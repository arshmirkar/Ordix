"""
ORDIX Hugging Face GGUF Search & Resumable USB Downloader
"""

from __future__ import annotations

import json
import os
import re
import shutil
import threading
import time
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional

from . import paths as P

DOWNLOAD_LOCK = threading.Lock()
DOWNLOAD_JOBS: Dict[str, Dict[str, Any]] = {}


def usb_free_gb() -> float:
    try:
        return round(shutil.disk_usage(P.MODELS_DIR).free / (1024 ** 3), 2)
    except Exception:
        return 0.0


def search_hf_gguf(query: str) -> List[Dict[str, Any]]:
    q = urllib.parse.quote((query or "").strip())
    url = f"https://huggingface.co/api/models?search={q}&filter=gguf&sort=downloads&direction=-1&limit=18"
    req = urllib.request.Request(url, headers={"User-Agent": "ORDIX-Local/1.2"})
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


def list_hf_gguf_files(repo_id: str) -> List[Dict[str, Any]]:
    safe_repo = "/".join(urllib.parse.quote(p, safe="") for p in repo_id.strip("/").split("/"))
    url = f"https://huggingface.co/api/models/{safe_repo}/tree/main?recursive=true"
    req = urllib.request.Request(url, headers={"User-Agent": "ORDIX-Local/1.2"})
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


def start_model_download(
    url: str,
    filename: str = "",
    on_complete: Optional[Callable[[], Any]] = None,
) -> Dict[str, Any]:
    url = (url or "").strip()
    if not re.match(r"^https?://", url, re.IGNORECASE):
        raise ValueError("URL must start with http:// or https://")

    raw_name = (filename or "").strip() or os.path.basename(urllib.parse.urlsplit(url).path)
    raw_name = urllib.parse.unquote(raw_name)
    safe_name = re.sub(r"[^A-Za-z0-9._\-]+", "_", raw_name).strip("._") or f"model_{int(time.time())}.gguf"
    if not safe_name.lower().endswith(".gguf"):
        safe_name += ".gguf"

    final_path = os.path.join(P.MODELS_DIR, safe_name)
    part_path = final_path + ".part"
    job_id = f"dl_{int(time.time() * 1000)}"

    job: Dict[str, Any] = {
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

    def _worker() -> None:
        try:
            existing_bytes = os.path.getsize(part_path) if os.path.exists(part_path) else 0
            headers = {"User-Agent": "ORDIX-Local/1.2"}
            if existing_bytes > 0:
                headers["Range"] = f"bytes={existing_bytes}-"

            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                status_code = getattr(resp, "status", 200)
                is_resume = status_code == 206 and existing_bytes > 0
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
            if on_complete:
                on_complete()
        except Exception as e:
            with DOWNLOAD_LOCK:
                job["status"] = "error"
                job["error"] = str(e)[:140]

    threading.Thread(target=_worker, daemon=True).start()
    return {k: v for k, v in job.items() if k != "cancel"}


def cancel_download(job_id: str) -> None:
    with DOWNLOAD_LOCK:
        if job_id in DOWNLOAD_JOBS:
            DOWNLOAD_JOBS[job_id]["cancel"] = True


def list_downloads() -> List[Dict[str, Any]]:
    with DOWNLOAD_LOCK:
        jobs = [{k: v for k, v in j.items() if k != "cancel"} for j in DOWNLOAD_JOBS.values()]
    jobs.sort(key=lambda x: x["id"], reverse=True)
    return jobs
