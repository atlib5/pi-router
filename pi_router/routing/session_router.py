from dataclasses import dataclass, field
from pi_router.policy.engine import PolicyEngine
from pi_router.cost.estimator import estimate, CostEstimate
from pi_router.tracing.logger import write_decision


# Kept in sync with policy.yaml by a test (see test_session_router.py).
TIER_TO_PROVIDER_MODEL = {
    "strong": ("gemini", "gemini-3.8-flash"),
    "mid":    ("gemini", "gemini-3.5-flash-lite"),
    "cheap":  ("groq",   "openai/gpt-oss-20b"),
}

def tier_of(provider: str, model: str) -> str | None:
    for tier, pair in TIER_TO_PROVIDER_MODEL.items():
        if pair == (provider, model):
            return tier
    return None


@dataclass
class SessionState:
    task_id: str
    task_path: str
    current_provider: str
    current_model: str
    current_effort: str
    cache_warm: bool
    prefix_tokens: int
    output_tokens_assumed: int
    cost_so_far_usd: float
    signals: dict = field(default_factory=dict)


@dataclass
class SessionDecision:
    applied: bool
    provider: str
    model: str
    effort: str
    policy_rule: str
    policy_reason: str
    estimate: CostEstimate
    recommendation: object  # EngineRecommendation


class SessionRouter:
    def __init__(self, policy: PolicyEngine, pricing: dict, trace_path: str):
        self.policy = policy
        self.pricing = pricing
        self.trace_path = trace_path

    def route(self, engine, state: SessionState) -> SessionDecision:
        recommendation = engine.recommend(state.signals)
        cand_provider, cand_model = TIER_TO_PROVIDER_MODEL[recommendation.suggested_tier]

        est = estimate(
            prefix_tokens=state.prefix_tokens,
            output_tokens_assumed=state.output_tokens_assumed,
            current_provider=state.current_provider,
            current_model=state.current_model,
            candidate_provider=cand_provider,
            candidate_model=cand_model,
            cache_warm=state.cache_warm,
            pricing=self.pricing,
        )

        current_tier = tier_of(state.current_provider, state.current_model) or "cheap"

        decision = self.policy.decide(
            suggested_tier=recommendation.suggested_tier,
            suggested_effort=recommendation.suggested_effort,
            task_path=state.task_path,
            cache_warm=state.cache_warm,
            prefix_tokens=state.prefix_tokens,
            cost_so_far_usd=state.cost_so_far_usd,
            current_tier=current_tier,
            stay_usd=est.stay_usd,
            switch_usd=est.switch_usd,
            break_even_calls=est.break_even_calls,
        )


        # What actually runs: the policy's choice if allowed, otherwise
        # stay on the previous model.
        if decision.allowed:
            applied_provider = cand_provider
            applied_model    = decision.selected_model
            applied_effort   = decision.selected_effort
        else:
            applied_provider = state.current_provider
            applied_model    = state.current_model
            applied_effort   = state.current_effort

        write_decision(self.trace_path, {
            "task_id": state.task_id,
            "routing_level": "session",
            "engine": recommendation.engine,
            "engine_inputs": recommendation.inputs,
            "engine_recommendation": {
                "suggested_tier": recommendation.suggested_tier,
                "suggested_effort": recommendation.suggested_effort,
                "explanation": recommendation.explanation,
            },
            "engine_confidence": recommendation.confidence,
            "policy_version": self.policy.version,
            "policy_rule": decision.rule,
            "previous_model": state.current_model,
            "previous_tier": current_tier,
            "selected_model": applied_model,            "selected_model": applied_model,
            "selected_effort": applied_effort,
            "stay_estimate_usd": est.stay_usd,
            "switch_estimate_usd": est.switch_usd,
            "break_even_calls": est.break_even_calls,
            "cache_warm": est.cache_warm,
            "prefix_tokens": est.prefix_tokens,
        })

        return SessionDecision(
            applied=decision.allowed,
            provider=applied_provider,
            model=applied_model,
            effort=applied_effort,
            policy_rule=decision.rule,
            policy_reason=decision.reason,
            estimate=est,
            recommendation=recommendation,
        )