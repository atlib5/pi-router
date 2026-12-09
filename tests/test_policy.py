import pytest
from pi_router.policy.engine import PolicyEngine

@pytest.fixture
def policy():
    return PolicyEngine("pi_router/policy/policy.yaml")

def test_sensitive_path_floors_cheap_engine(policy):
    d = policy.decide(
        suggested_tier="cheap", suggested_effort="low",
        task_path="src/payments/charge.py",
        cache_warm=False, prefix_tokens=1000, cost_so_far_usd=0.0,
        current_tier="cheap",
    )
    assert d.allowed is True
    assert d.rule == "sensitive_path_floor"
    assert d.selected_model == "gemini-2.5-pro"

def test_cost_ceiling_blocks_switch(policy):
    d = policy.decide(
        suggested_tier="cheap", suggested_effort="low",
        task_path="src/util.py",
        cache_warm=False, prefix_tokens=1000, cost_so_far_usd=2.50,
        current_tier="strong",
    )
    assert d.allowed is False
    assert d.rule == "cost_ceiling"

def test_warm_cache_heuristic_fires_without_estimate(policy):
    d = policy.decide(
        suggested_tier="cheap", suggested_effort="low",
        task_path="src/util.py",
        cache_warm=True, prefix_tokens=50_000, cost_so_far_usd=0.1,
        current_tier="strong",
        # no stay_usd/switch_usd/break_even_calls -> heuristic fallback
    )
    assert d.allowed is False
    assert d.rule == "no_switch_warm_cache_heuristic"

def test_estimate_driven_no_switch_blocks_uneconomic_step_down(policy):
    """Step-down whose break-even is too far away is blocked."""
    d = policy.decide(
        suggested_tier="cheap", suggested_effort="low",
        task_path="src/util.py",
        cache_warm=True, prefix_tokens=60_000, cost_so_far_usd=0.1,
        current_tier="strong",
        stay_usd=0.024, switch_usd=0.12, break_even_calls=8,
    )
    assert d.allowed is False
    assert d.rule == "no_switch_estimate_uneconomic"

def test_estimate_driven_allows_cheaper_step_down(policy):
    """Step-down that is cheaper on this call is allowed."""
    d = policy.decide(
        suggested_tier="cheap", suggested_effort="low",
        task_path="src/util.py",
        cache_warm=True, prefix_tokens=60_000, cost_so_far_usd=0.1,
        current_tier="strong",
        stay_usd=0.024, switch_usd=0.003, break_even_calls=1,
    )
    assert d.allowed is True
    assert d.rule == "engine_recommendation_allowed"

def test_step_up_is_not_blocked_by_break_even_rule(policy):
    """Even when the next call is dearer, a step-up is allowed subject only
    to the cost ceiling — the economic break-even rule does not apply."""
    d = policy.decide(
        suggested_tier="strong", suggested_effort="high",
        task_path="src/util.py",
        cache_warm=True, prefix_tokens=60_000, cost_so_far_usd=0.5,
        current_tier="cheap",
        stay_usd=0.00029, switch_usd=0.01125, break_even_calls=999_999,
    )
    assert d.allowed is True
    assert d.rule == "engine_recommendation_allowed"

def test_normal_recommendation_allowed(policy):
    d = policy.decide(
        suggested_tier="mid", suggested_effort="medium",
        task_path="src/util.py",
        cache_warm=False, prefix_tokens=1000, cost_so_far_usd=0.1,
        current_tier="mid",
    )
    assert d.allowed is True
    assert d.rule == "engine_recommendation_allowed"