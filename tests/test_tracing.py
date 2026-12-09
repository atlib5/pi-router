import json, tempfile, os
from pi_router.tracing.logger import write_decision, read_decisions

def test_decision_round_trips():
    record = {
        "task_id": "demo-1", "routing_level": "session",
        "engine": "rule_engine_v1",
        "engine_inputs": {"failed_tests": 1},
        "engine_recommendation": {"suggested_tier": "strong"},
        "engine_confidence": 0.8,
        "policy_version": "1.0.0", "policy_rule": "engine_recommendation_allowed",
        "previous_model": "groq-llama-3.1-8b-instant",
        "selected_model": "gemini-2.5-pro", "selected_effort": "high",
        "stay_estimate_usd": 0.02, "switch_estimate_usd": 0.08,
        "break_even_calls": 3, "cache_warm": True, "prefix_tokens": 60000,
    }
    with tempfile.NamedTemporaryFile("w+", suffix=".jsonl", delete=False) as f:
        path = f.name
    try:
        write_decision(path, record)
        records = read_decisions(path)
        assert len(records) == 1
        assert records[0]["selected_model"] == "gemini-2.5-pro"
    finally:
        os.unlink(path)

def test_missing_field_raises():
    import pytest
    from pi_router.tracing.logger import write_decision
    with pytest.raises(ValueError):
        write_decision("/tmp/x.jsonl", {"task_id": "t"})