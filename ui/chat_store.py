import json
import os
import re
import time
import zipfile
import uuid

TURN_META_RE = re.compile(r"<!--\s*ORDIX_TURN\s+(\{.*?\})\s*-->\s*\n?")


class ChatStore:
    def __init__(self, chats_dir: str, keep_active: int = 15, max_days: int = 7):
        self.chats_dir = chats_dir
        self.active_dir = os.path.join(chats_dir, "active")
        self.archive_dir = os.path.join(chats_dir, "archive")
        self.keep_active = keep_active
        self.max_days = max_days
        for d in (self.chats_dir, self.active_dir, self.archive_dir):
            os.makedirs(d, exist_ok=True)

    @staticmethod
    def _write_text_atomic(path: str, text: str):
        tmp = f"{path}.{uuid.uuid4().hex[:6]}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        for i in range(6):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if i == 5:
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
                    raise
                time.sleep(0.05 * (i + 1))


    @staticmethod
    def safe_chat_id(cid: str) -> str:
        clean = re.sub(r"[^A-Za-z0-9_\-]+", "", cid or "").strip()
        return clean or f"chat_{int(time.time() * 1000)}"

    def chat_path(self, cid: str) -> str:
        return os.path.join(self.active_dir, f"{self.safe_chat_id(cid)}.md")

    def migrate_root_chats(self):
        """One-time move of any loose chats/*.md into chats/active/."""
        for fname in os.listdir(self.chats_dir):
            if fname.endswith(".md"):
                src = os.path.join(self.chats_dir, fname)
                dst = os.path.join(self.active_dir, fname)
                if os.path.isfile(src) and not os.path.exists(dst):
                    os.replace(src, dst)

    def _parse_chat_md(self, cid: str, text: str) -> dict:
        clean_id = self.safe_chat_id(cid)
        title = clean_id
        tokens = 0
        messages = []

        for line in text.splitlines():
            if line.startswith("# "):
                title = line[2:].strip() or clean_id
            elif line.startswith("<!-- ORDIX_META "):
                try:
                    raw_meta = line[len("<!-- ORDIX_META "):-len(" -->")].strip()
                    meta = json.loads(raw_meta)
                    tokens = int(meta.get("tokens") or 0)
                except Exception:
                    pass

        matches = list(TURN_META_RE.finditer(text))
        if matches:
            for i, m in enumerate(matches):
                try:
                    t_meta = json.loads(m.group(1))
                except Exception:
                    t_meta = {"role": "assistant"}
                start = m.end()
                end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
                body = text[start:end].strip()
                body = re.sub(r"^###\s+(User|Assistant)\s*\n+", "", body)
                t_meta["text"] = body
                messages.append(t_meta)
            return {"id": clean_id, "title": title, "messages": messages, "tokens": tokens}

        # Backward compatibility for legacy ORDIX_CHAT_JSON files
        m = re.search(r"<!-- ORDIX_CHAT_JSON\n(.*?)\n-->", text, flags=re.DOTALL)
        if m:
            try:
                parsed = json.loads(m.group(1))
                if isinstance(parsed, dict):
                    messages = parsed.get("messages") or []
                    tokens = int(parsed.get("tokens") or 0)
                elif isinstance(parsed, list):
                    messages = parsed
            except Exception:
                pass
        return {"id": clean_id, "title": title, "messages": messages, "tokens": tokens}

    def archive_old_chats(self):
        """Compress older .md chats into chats/archive/YYYY-MM.zip, keeping recent ones as plain .md."""
        self.migrate_root_chats()
        files = []
        for fname in os.listdir(self.active_dir):
            if fname.endswith(".md"):
                fpath = os.path.join(self.active_dir, fname)
                files.append((os.path.getmtime(fpath), fname, fpath))

        files.sort(key=lambda x: x[0], reverse=True)
        cutoff = time.time() - (self.max_days * 86400)

        for idx, (mtime, fname, fpath) in enumerate(files):
            if idx < self.keep_active or mtime >= cutoff:
                continue
            ym = time.strftime("%Y-%m", time.localtime(mtime))
            zip_path = os.path.join(self.archive_dir, f"{ym}.zip")
            try:
                with zipfile.ZipFile(zip_path, "a", compression=zipfile.ZIP_DEFLATED) as zf:
                    if fname not in zf.namelist():
                        zf.write(fpath, arcname=fname)
                os.remove(fpath)
            except Exception:
                pass

    def list_chats(self) -> list[dict]:
        self.migrate_root_chats()
        out = []
        seen = set()

        # 1. Active plain .md chats
        for fname in os.listdir(self.active_dir):
            if not fname.endswith(".md"):
                continue
            fpath = os.path.join(self.active_dir, fname)
            cid = fname[:-3]
            title = cid
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.startswith("# "):
                            title = line[2:].strip() or cid
                            break
            except Exception:
                pass
            seen.add(cid)
            out.append({
                "id": cid,
                "title": title,
                "updated": os.path.getmtime(fpath),
                "archived": False,
            })

        # 2. Archived .md chats inside YYYY-MM.zip
        for zname in sorted(os.listdir(self.archive_dir), reverse=True):
            if not zname.endswith(".zip"):
                continue
            zpath = os.path.join(self.archive_dir, zname)
            try:
                with zipfile.ZipFile(zpath, "r") as zf:
                    for info in zf.infolist():
                        if not info.filename.endswith(".md"):
                            continue
                        cid = info.filename[:-3]
                        if cid in seen:
                            continue
                        title = cid
                        try:
                            chunk = zf.read(info.filename).decode("utf-8", errors="ignore")
                            for line in chunk.splitlines()[:5]:
                                if line.startswith("# "):
                                    title = line[2:].strip() or cid
                                    break
                        except Exception:
                            pass
                        ts = time.mktime(info.date_time + (0, 0, -1))
                        seen.add(cid)
                        out.append({
                            "id": cid,
                            "title": title,
                            "updated": ts,
                            "archived": True,
                        })
            except Exception:
                pass

        out.sort(key=lambda c: c["updated"], reverse=True)
        return out

    def load_chat(self, cid: str) -> dict:
        clean_id = self.safe_chat_id(cid)
        fpath = self.chat_path(clean_id)
        if os.path.exists(fpath):
            with open(fpath, "r", encoding="utf-8") as f:
                return self._parse_chat_md(clean_id, f.read())

        target = f"{clean_id}.md"
        for zname in sorted(os.listdir(self.archive_dir), reverse=True):
            if not zname.endswith(".zip"):
                continue
            zpath = os.path.join(self.archive_dir, zname)
            try:
                with zipfile.ZipFile(zpath, "r") as zf:
                    if target in zf.namelist():
                        text = zf.read(target).decode("utf-8", errors="ignore")
                        data = self._parse_chat_md(clean_id, text)
                        data["archived"] = True
                        return data
            except Exception:
                pass

        return {"id": clean_id, "title": "New Pipeline Chat", "messages": [], "tokens": 0}

    def save_chat(self, chat_obj: dict) -> dict:
        os.makedirs(self.active_dir, exist_ok=True)
        cid = self.safe_chat_id(chat_obj.get("id", ""))
        title = (chat_obj.get("title") or "New Pipeline Chat").replace("\n", " ").strip()
        messages = chat_obj.get("messages") or []
        tokens = int(chat_obj.get("tokens") or 0)

        md_lines = [
            f"# {title}",
            f"_Updated: {time.strftime('%Y-%m-%d %H:%M:%S')}_",
            f"<!-- ORDIX_META {json.dumps({'tokens': tokens})} -->",
            "",
        ]
        for idx, msg in enumerate(messages, start=1):
            role = msg.get("role") or "assistant"
            label = "User" if role == "user" else "Assistant"
            text = (msg.get("text") or "").strip()
            meta = {k: v for k, v in msg.items() if k != "text"}
            meta.setdefault("id", idx)
            meta["role"] = role
            safe_meta = json.dumps(meta, ensure_ascii=False).replace("-->", "--\\u003e")
            md_lines.append(f"<!-- ORDIX_TURN {safe_meta} -->")
            md_lines.append(f"### {label}\n{text}\n")

        self._write_text_atomic(self.chat_path(cid), "\n".join(md_lines))
        return {"id": cid, "title": title}

    def delete_chat(self, cid: str) -> bool:
        """Deletes a chat from active/ or removes it from its archive .zip."""
        clean_id = self.safe_chat_id(cid)
        removed = False

        fpath = self.chat_path(clean_id)
        if os.path.exists(fpath):
            os.remove(fpath)
            removed = True

        target = f"{clean_id}.md"
        for zname in os.listdir(self.archive_dir):
            if not zname.endswith(".zip"):
                continue
            zpath = os.path.join(self.archive_dir, zname)
            try:
                with zipfile.ZipFile(zpath, "r") as zin:
                    names = zin.namelist()
                    if target not in names:
                        continue
                    remaining = [info for info in zin.infolist() if info.filename != target]
                    if not remaining:
                        zin.close()
                        os.remove(zpath)
                    else:
                        tmp_zip = zpath + ".tmp"
                        with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                            for info in remaining:
                                zout.writestr(info, zin.read(info.filename))
                        zin.close()
                        os.replace(tmp_zip, zpath)
                removed = True
            except Exception:
                pass
        return removed

    def clear_chats(self, include_archives: bool = False):
        for fname in os.listdir(self.active_dir):
            if fname.endswith(".md"):
                os.remove(os.path.join(self.active_dir, fname))
        if include_archives:
            for zname in os.listdir(self.archive_dir):
                if zname.endswith(".zip"):
                    os.remove(os.path.join(self.archive_dir, zname))
