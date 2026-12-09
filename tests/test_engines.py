from pi_router.engines.rule_engine import RuleEngine
from pi_router.engines.mock_llm_engine import MockLLMEngine
from pi_router.policy.engine import PolicyEngine


def test_engines_are_swappable_through_policy():
    policy = PolicyEngine("pi_router/policy/policy.yaml")
    signals = {"failed_tests": 1, "repeated_region_edits": 0,
               "turns_without_progress": 0}

    rule_rec = RuleEngine().recommend(signals)
    mock_rec = MockLLMEngine("strong").recommend(signals)

    for rec in (rule_rec, mock_rec):
        d = policy.decide(
            suggested_tier=rec.suggested_tier,
            suggested_effort=rec.suggested_effort,
            task_path="src/util.py",
            cache_warm=False, prefix_tokens=1000, cost_so_far_usd=0.0,
            current_tier="cheap",
        )
        assert d.selected_model in policy.cfg["allowed_models"]