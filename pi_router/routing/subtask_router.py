from dataclasses import dataclass
from pi_router.policy.engine import PolicyEngine
from pi_router.cost.estimator import estimate
from pi_router.tracing.logger import write_decision
from .spec_builder import SubTaskSpec
from .session_router import SessionState, TIER_TO_PROVIDER_MODEL, tier_of


@dataclass
class SubTaskDecision:
    provider: str
    model: str
    effort: str
    prompt: str
    estimated_first_call_usd: float


class SubTaskRouter:
    """Routes a sub-task into a fresh context with a written spec.

    Key economic fact: a sub-task's context is ALWAYS cold — the child has
    no cache of the parent's prefix. That makes a sub-task one of the cheap
    moments to switch, distinct from a between-call switch on a warm session.
    """
    def __init__(self, policy: PolicyEngine, pricing: dict, trace_path: str):
        self.policy = policy
        self.pricing = pricing
        self.trace_path = trace_path

    def route(
        self,
        task_id: str,
        parent_task_id: str,
        parent_state: SessionState,
        spec: SubTaskSpec,
        engine,
        preferred_tier: str = "mid",
    ) -> SubTaskDecision:
        spec_prompt = spec.to_prompt()
        spec_tokens = max(len(spec_prompt) // 4, 1)

        cand_provider, cand_model = TIER_TO_PROVIDER_MODEL[preferred_tier]

        est = estimate(
            prefix_tokens=spec_tokens,
            output_tokens_assumed=parent_state.output_tokens_assumed,
            current_provider=parent_state.current_provider,
            current_model=parent_state.current_model,
            candidate_provider=cand_provider,
            candidate_model=cand_model,
            cache_warm=False,  # sub-task context is a fresh cache
            pricing=self.pricing,
        )

        effort_map = {"strong": "high", "mid": "medium", "cheap": "low"}
        parent_tier = tier_of(parent_state.current_provider, parent_state.current_model) or "cheap"

        decision = self.policy.decide(
            suggested_tier=preferred_tier,
            suggested_effort=effort_map[preferred_tier],
            task_path=parent_state.task_path,
            cache_warm=False,
            prefix_tokens=spec_tokens,
            cost_so_far_usd=parent_state.cost_so_far_usd,
            current_tier=parent_tier,
            stay_usd=est.stay_usd,
            switch_usd=est.switch_usd,
            break_even_calls=est.break_even_calls,
        )

        applied_provider = cand_provider if decision.allowed else parent_state.current_provider
        applied_model    = decision.selected_model if decision.allowed else parent_state.current_model
        applied_effort   = decision.selected_effort if decision.allowed else parent_state.current_effort

        write_decision(self.trace_path, {
            "task_id": task_id,
            "parent_task_id": parent_task_id,
            "routing_level": "subtask",
            "engine": engine.name,
            "engine_inputs": {"preferred_tier": preferred_tier, "spec_tokens": spec_tokens},
            "engine_recommendation": {
                "suggested_tier": preferred_tier,
                "suggested_effort": effort_map[preferred_tier],
                "explanation": f"sub-task spec is {spec_tokens} tokens; cache is cold",
            },
            "engine_confidence": 0.7,
            "policy_version": self.policy.version,
            "policy_rule": decision.rule,
            "previous_model": parent_state.current_model,
            "previous_tier": parent_tier,
            "selected_model": applied_model,
            "selected_effort": applied_effort,
            "stay_estimate_usd": est.stay_usd,
            "switch_estimate_usd": est.switch_usd,
            "break_even_calls": est.break_even_calls,
            "cache_warm": False,
            "prefix_tokens": spec_tokens,
        })

        return SubTaskDecision(
            provider=applied_provider,
            model=applied_model,
            effort=applied_effort,
            prompt=spec_prompt,
            estimated_first_call_usd=est.switch_usd,
        )