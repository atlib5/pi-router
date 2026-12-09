import json, tempfile, os
from pi_router.commands.route import route_command, route_receipt
from pi_router.commands.switch_off import SwitchState, switch_off_command, switch_on_command


SAMPLE_TRACE = [
    {
        "decision_id": "d1", "task_id": "t1", "routing_level": "session",
        "engine": "rule_engine_v1", "engine_inputs": {}, "engine_recommendation": {},
        "engine_confidence": 0.5, "policy_version": "1.0.0",
        "policy_rule": "engine_recommendation_allowed",
        "previous_model": "groq-llama-3.1-8b-instant",
        "previous_tier": "cheap",
        "selected_model": "gemini-2.5-pro", "selected_effort": "high",
        "stay_estimate_usd": 0.00029, "switch_estimate_usd": 0.01125,
        "break_even_calls": 999_999, "cache_warm": False, "prefix_tokens": 5000,
        "actual_cached_tokens": 0, "actual_uncached_tokens": 5000,
        "actual_output_tokens": 500, "actual_cost_usd": 0.00775,
        "task_outcome": "passed",
    },
    {
        "decision_id": "d2", "task_id": "t1", "routing_level": "session",
        "engine": "rule_engine_v1", "engine_inputs": {}, "engine_recommendation": {},
        "engine_confidence": 0.5, "policy_version": "1.0.0",
        "policy_rule": "engine_recommendation_allowed",
        "previous_model": "gemini-2.5-pro",
        "previous_tier": "strong",
        "selected_model": "gemini-2.5-pro", "selected_effort": "high",
        "stay_estimate_usd": 0.005, "switch_estimate_usd": 0.005,
        "break_even_calls": 1, "cache_warm": True, "prefix_tokens": 8000,
        "actual_cached_tokens": 8000, "actual_uncached_tokens": 0,
        "actual_output_tokens": 400, "actual_cost_usd": 0.0055,
        "task_outcome": "passed",
    },
]


def _write_sample(path):
    with open(path, "w", encoding="utf-8") as f:
        for rec in SAMPLE_TRACE:
            f.write(json.dumps(rec) + "\n")


def test_route_command_reads_recent():
    with tempfile.NamedTemporaryFile("w+", suffix=".jsonl", delete=False) as f:
        path = f.name
    try:
        _write_sample(path)
        out = route_command(path, n=5)
        assert "Last 2 routing decision" in out
        assert "switched groq-llama-3.1-8b-instant -> gemini-2.5-pro" in out
        assert "policy rule 'engine_recommendation_allowed'" in out
        assert "cost: stay $" in out
        assert "vs switch $" in out
        assert "break-even after" in out
    finally:
        os.unlink(path)


def test_route_command_empty_trace():
    with tempfile.NamedTemporaryFile("w+", suffix=".jsonl", delete=False) as f:
        path = f.name
    try:
        out = route_command(path)
        assert "No routing decisions" in out
    finally:
        os.unlink(path)


def test_receipt_summarises_cost_and_mix():
    with tempfile.NamedTemporaryFile("w+", suffix=".jsonl", delete=False) as f:
        path = f.name
    try:
        _write_sample(path)
        prices = {"input_per_mtok": 1.25, "output_per_mtok": 10.00,
                  "cache_read_per_mtok": 0.3125}
        out = route_receipt(path, "gemini-2.5-pro", prices)
        assert "Model mix" in out
        assert "Cache hit rate" in out
        assert "ESTIMATE" in out
        assert "gemini-2.5-pro" in out
        assert "Actual cost:" in out
    finally:
        os.unlink(path)


def test_switch_off_persists():
    with tempfile.NamedTemporaryFile("w+", suffix=".json", delete=False) as f:
        path = f.name
    try:
        st = SwitchState(path, default_enabled=True)
        assert st.enabled is True
        assert st.pinned_model is None
        msg = switch_off_command(st, "gemini-2.5-pro")
        assert "Routing OFF" in msg
        # Reload from disk
        st2 = SwitchState(path)
        assert st2.enabled is False
        assert st2.pinned_model == "gemini-2.5-pro"
        msg2 = switch_on_command(st2)
        assert "Routing ON" in msg2
        st3 = SwitchState(path)
        assert st3.enabled is True
        assert st3.pinned_model is None
    finally:
        os.unlink(path)


def test_switch_state_survives_corrupt_file():
    import tempfile, os
    from pi_router.commands.switch_off import SwitchState
    with tempfile.NamedTemporaryFile("w+", suffix=".json", delete=False) as f:
        f.write("{not valid json")
        path = f.name
    try:
        st = SwitchState(path, default_enabled=True)
        assert st.enabled is True  # fell back to default, did not crash
        assert st.pinned_model is None
    finally:
        os.unlink(path)