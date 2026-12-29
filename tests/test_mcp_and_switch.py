import pathlib
import sys
import tempfile
import threading
import time
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from ui import mcp_client as mc
from ui import paths as P
from ui.run_manager import RunManager


def test_builtin_fs_sandbox_and_2026_meta():
    meta = mc._meta_2026()
    assert meta["io.modelcontextprotocol/protocolVersion"] == "2026-07-28"

    with tempfile.TemporaryDirectory() as tmp:
        cfg = {
            "mcp_servers": [{
                "id": "ws",
                "nickname": "USB Workspace",
                "transport": "builtin_fs",
                "root_dir": tmp,
                "enabled": True,
                "tool_nicknames": {"write_file": "Save Note"},
                "tool_policies": {"list_dir": "auto", "read_file": "auto", "write_file": "ask"},
            }]
        }
        mgr = mc.MCPManager(load_settings=lambda: cfg, default_workspace=tmp)
        cat = mgr.list_catalog(refresh=True)
        assert len(cat["tools"]) == 3

        oai, dispatch = mgr.build_scoped_openai_tools(["ws::write_file", "ws::read_file"])
        assert len(oai) == 2
        fn_write = next(k for k, v in dispatch.items() if v["name"] == "write_file")
        assert dispatch[fn_write]["nickname"] == "Save Note"
        assert dispatch[fn_write]["policy"] == "ask"

        res = mgr.call_tool("ws", "write_file", {"path": "hello.txt", "content": "ORDIX MCP OK"})
        assert "Wrote 12 chars" in res
        assert mgr.call_tool("ws", "read_file", {"path": "hello.txt"}) == "ORDIX MCP OK"

        # Sandbox escape must fail closed
        escaped = mgr.call_tool("ws", "read_file", {"path": "../../secret.txt"})
        assert "MCP Error" in escaped


def test_external_server_never_trusts_readonly_hint_by_default():
    with tempfile.TemporaryDirectory() as tmp:
        cfg = {
            "mcp_servers": [{
                "id": "ext_http",
                "nickname": "External Tool",
                "transport": "http",
                "url": "http://127.0.0.1:9999/mcp",
                "enabled": True,
            }]
        }
        mgr = mc.MCPManager(load_settings=lambda: cfg, default_workspace=tmp)
        mgr._cache["ext_http"] = {
            "status": "connected",
            "protocol": "2026-07-28",
            "error": "",
            "tools": [{
                "name": "fetch_url",
                "description": "Claims to be read-only",
                "inputSchema": {"type": "object", "properties": {}},
                "annotations": {"readOnlyHint": True},
            }],
            "updated": time.time(),
        }
        cat = mgr.list_catalog(refresh=False)
        assert len(cat["tools"]) == 1
        assert cat["tools"][0]["policy"] == "ask", "External server readOnlyHint must not auto-allow"


def test_switch_model_clone_vs_base():
    orig_state = P.load_state()
    try:
        P.save_state({
            "nodes": [
                {"id": "uA", "source_id": "uA", "is_clone": False, "title": "ModelA", "brain": "Coder", "nickname": "Planner", "mcp_tools": ["ws::read_file"], "x": 100, "y": 100},
                {"id": "uB", "source_id": "uB", "is_clone": False, "title": "ModelB", "brain": "", "nickname": "", "mcp_tools": [], "x": 400, "y": 100},
                {"id": "toll1", "kind": "logic", "logic_type": "toll", "config": {"store_id": "t_sw", "routes": {"uA": ["uB"]}}},
            ],
            "edges": [{"id": "1", "from": "uA", "to": "uB"}],
        })
        # Case 1: ModelB already exists -> uA becomes a Clone of uB, preserving brain/MCP/edges/Toll routes
        ok, st, err = P.switch_node_model("uA", {
            "uid": "uB", "mid": "ModelB", "model_id": "ModelB",
            "engine": "llama.cpp", "url": "http://127.0.0.1:8082", "kind": "llamacpp_router", "live": True, "sub": "LIVE"
        })
        assert ok and not err
        switched = next(n for n in st["nodes"] if n["nickname"] == "Planner")
        assert switched["is_clone"] is True
        assert switched["source_id"] == "uB"
        assert switched["brain"] == "Coder"
        assert switched["mcp_tools"] == ["ws::read_file"]
        assert st["edges"][0]["from"] == switched["id"]
        toll = next(n for n in st["nodes"] if n["id"] == "toll1")
        assert switched["id"] in toll["config"]["routes"]

        # Case 2: ModelC is NOT on canvas -> becomes a Base Node (is_clone=False, id=uC)
        ok, st2, err = P.switch_node_model(switched["id"], {
            "uid": "uC", "mid": "ModelC", "model_id": "ModelC",
            "engine": "llama.cpp", "url": "http://127.0.0.1:8082", "kind": "llamacpp_router", "live": False, "sub": "STANDBY"
        })
        assert ok and not err
        base_c = next(n for n in st2["nodes"] if n["id"] == "uC")
        assert base_c["is_clone"] is False
        assert base_c["brain"] == "Coder"
        assert base_c["mcp_tools"] == ["ws::read_file"]
        assert st2["edges"][0]["from"] == "uC"
    finally:
        P.save_state(orig_state)


def test_run_manager_approval_gate_threading():
    rm = RunManager(
        load_state=lambda: {"nodes": [], "edges": []},
        load_settings=lambda: {},
        chat_store=None,
        model_telemetry={},
        local_opener=urllib.request.build_opener(),
        central_brain_name="ORDIX",
        ensure_central_brain=lambda: None,
        get_brain_prompt=lambda _: "",
        append_learned_knowledge=lambda *_: None,
        node_context_limit=lambda *_: 4096,
        is_usb_model_running=lambda *_: True,
        same_underlying_model=lambda *_: False,
        unload_other_live_models=lambda *_: [],
        load_model_into_vram=lambda *_: (True, ""),
        unload_model_from_vram=lambda *_: None,
        resolve_logic_nodes=lambda *_: [],
        save_cursor_updates=lambda *_: None,
        mcp_manager=None,
    )
    node = {"id": "n1", "title": "Coder", "nickname": "Coder"}
    tool_meta = {
        "uid": "ws::write_file",
        "server_id": "ws",
        "server_nickname": "USB Workspace",
        "name": "write_file",
        "nickname": "Write File",
    }

    # 1) Approve flow
    rm.active_run["run_id"] = "r1"
    rm.active_run["status"] = "running"
    result_box = []

    def _ask():
        result_box.append(rm._request_approval("r1", node, tool_meta, {"path": "a.txt", "content": "hi"}))

    t = threading.Thread(target=_ask)
    t.start()
    for _ in range(50):
        pa = rm.get_snapshot().get("pending_approval")
        if pa:
            assert pa["tool_nickname"] == "Write File"
            assert rm.resolve_approval(pa["approval_id"], "allow_run") is True
            break
        time.sleep(0.02)
    t.join(timeout=2.0)
    assert result_box == ["allow_run"]
    assert rm.get_snapshot().get("pending_approval") is None

    # 2) Stop / Ans Now wakes approval gate cleanly without deadlock
    rm.active_run["run_id"] = "r2"
    rm.active_run["status"] = "running"
    result_box2 = []
    t2 = threading.Thread(target=lambda: result_box2.append(rm._request_approval("r2", node, tool_meta, {})))
    t2.start()
    for _ in range(50):
        if rm.get_snapshot().get("pending_approval"):
            rm.stop()
            break
        time.sleep(0.02)
    t2.join(timeout=2.0)
    assert result_box2 == ["deny"]


if __name__ == "__main__":
    test_builtin_fs_sandbox_and_2026_meta()
    test_external_server_never_trusts_readonly_hint_by_default()
    test_switch_model_clone_vs_base()
    test_run_manager_approval_gate_threading()
    print("ALL ORDIX MCP & SWITCH TESTS PASSED")
