import yaml, tempfile, os
from pi_router.engines.rule_engine import RuleEngine
from pi_router.policy.engine import PolicyEngine
from pi_router.routing.session_router import (
    SessionRouter, SessionState, TIER_TO_PROVIDER_MODEL,
)
from pi_router.tracing.logger import read_decisions


def load_pricing():
    with open("pi_router/cost/pricing.yaml") as f:
        return yaml.safe_load(f)


def make_router(path):
    return SessionRouter(
        policy=PolicyEngine("pi_router/policy/policy.yaml"),
        pricing=load_pricing(),
        trace_path=path,
    )


def test_tier_map_matches_policy():
    p = PolicyEngine("pi_router/policy/policy.yaml")
    for tier, (provider, model) in TIER_TO_PROVIDER_MODEL.items():
        assert model in p.cfg["tiers"][tier]["models"], (
            f"{tier} -> {provider}/{model} not in policy.yaml"
        )


def test_step_up_writes_trace():
    with tempfile.NamedTemporaryFile("w+", suffix=".jsonl", delete=False) as f:
        path = f.name
    try:
        router = make_router(path)
        state = SessionState(
            task_id="t1", task_path="src/util.py",
            current_provider="groq", current_model="groq-llama-3.1-8b-instant",
            current_effort="low",
            cache_warm=False, prefix_tokens=5000,
            output_tokens_assumed=500, cost_so_far_usd=0.01,
            signals={"failed_tests": 1, "repeated_region_edits": 0,
                     "turns_without_progress": 3},
        )
        decision = router.route(RuleEngine(), state)
        assert decision.applied is True
        assert decision.model == "gemini-2.5-pro"
        records = read_decisions(path)
        assert len(records) == 1
        assert records[0]["routing_level"] == "session"
        assert records[0]["selected_model"] == "gemini-2.5-pro"
        assert records[0]["policy_rule"] == "engine_recommendation_allowed"
    finally:
        os.unlink(path)


def test_sensitive_path_floors_engine_recommendation():
    with tempfile.NamedTemporaryFile("w+", suffix=".jsonl", delete=False) as f:
        path = f.name
    try:
        router = make_router(path)
        state = SessionState(
            task_id="t2", task_path="src/payments/charge.py",
            current_provider="groq", current_model="groq-llama-3.1-8b-instant",
            current_effort="low",
            cache_warm=False, prefix_tokens=2000,
            output_tokens_assumed=500, cost_so_far_usd=0.0,
            signals={},  # no signals -> engine recommends cheap
        )
        decision = router.route(RuleEngine(), state)
        assert decision.model == "gemini-2.5-pro"
        assert decision.policy_rule == "sensitive_path_floor"
        records = read_decisions(path)
        assert records[0]["policy_rule"] == "sensitive_path_floor"
    finally:
        os.unlink(path)