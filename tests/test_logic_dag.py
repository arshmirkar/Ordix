import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from ui import logic_engine as le


def test_log_to_toll_to_model():
    state = {
        "nodes": [
            {"id": "m1", "title": "Planner", "kind": "llamacpp_router", "live": True},
            {"id": "m2", "title": "Coder", "kind": "llamacpp_router", "live": True},
            {"id": "log1", "kind": "logic", "logic_type": "log", "config": {"store_id": "t_log1"}},
            {"id": "toll1", "kind": "logic", "logic_type": "toll", "config": {"store_id": "t_toll1", "routes": {}}},
        ],
        "edges": [
            {"id": "1", "from": "m1", "to": "log1"},
            {"id": "2", "from": "log1", "to": "toll1"},
            {"id": "3", "from": "toll1", "to": "m2"},
        ],
    }
    plan = le.build_execution_plan(state)
    steps = plan["steps"]
    assert [s["node"]["id"] for s in steps] == ["m1", "m2"], f"Bad order: {steps}"
    assert steps[0]["write_logic_ids"] == ["log1"]
    assert steps[0]["feeds_tolls"] == ["toll1"]
    assert steps[1]["read_logic_ids"] == ["log1"], f"m2 missed log1: {steps[1]}"
    assert plan["toll_totals"] == {"toll1": 1}


def test_toll_custom_crossbar_routes():
    state = {
        "nodes": [
            {"id": "m1", "title": "A", "kind": "llamacpp_router"},
            {"id": "m2", "title": "B", "kind": "llamacpp_router"},
            {"id": "m3", "title": "C", "kind": "llamacpp_router"},
            {"id": "log1", "kind": "logic", "logic_type": "log", "config": {"store_id": "t_log2"}},
            {"id": "toll1", "kind": "logic", "logic_type": "toll", "config": {
                "store_id": "t_toll2",
                "routes": {"log1": ["m2"], "m1": ["m3"]},
            }},
        ],
        "edges": [
            {"id": "1", "from": "m1", "to": "log1"},
            {"id": "2", "from": "m1", "to": "toll1"},
            {"id": "3", "from": "log1", "to": "toll1"},
            {"id": "4", "from": "toll1", "to": "m2"},
            {"id": "5", "from": "toll1", "to": "m3"},
        ],
    }
    plan = le.build_execution_plan(state)
    by_node = {s["node"]["id"]: s for s in plan["steps"]}
    assert by_node["m2"]["read_logic_ids"] == ["log1"]
    assert by_node["m2"]["in_step_ids"] == []
    assert by_node["m3"]["read_logic_ids"] == []
    assert by_node["m3"]["in_step_ids"] == [by_node["m1"]["step_id"]]
    assert plan["toll_totals"] == {"toll1": 2}
    assert by_node["m1"]["feeds_tolls"] == ["toll1", "toll1"]


def test_nonempty_log_validation_and_gbnf():
    ln = {"id": "log1", "kind": "logic", "logic_type": "log", "title": "Log", "config": {"store_id": "t_log3"}}
    spec = le.build_commit_spec([], [ln])
    assert spec is not None
    assert "jstrne" in spec["gbnf"]
    assert not le.validate_commit_payload({"log_1": "   "}, spec)
    assert le.validate_commit_payload({"log_1": "Created foo()"}, spec)


if __name__ == "__main__":
    test_log_to_toll_to_model()
    test_toll_custom_crossbar_routes()
    test_nonempty_log_validation_and_gbnf()
    print("ALL ORDIX DAG & GBNF TESTS PASSED")
