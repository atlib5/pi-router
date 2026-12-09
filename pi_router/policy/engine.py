import yaml
from dataclasses import dataclass

@dataclass
class PolicyDecision:
    allowed: bool
    selected_model: str
    selected_effort: str
    rule: str
    reason: str

class PolicyEngine:
    def __init__(self, path: str):
        with open(path) as f:
            self.cfg = yaml.safe_load(f)
        self.version = self.cfg["version"]

    def tier_to_model(self, tier: str) -> str:
        return self.cfg["tiers"][tier]["models"][0]

    def decide(
        self,
        suggested_tier: str,
        suggested_effort: str,
        task_path: str,
        cache_warm: bool,
        prefix_tokens: int,
        cost_so_far_usd: float,
        current_tier: str,
        stay_usd: float | None = None,
        switch_usd: float | None = None,
        break_even_calls: int | None = None,
    ) -> PolicyDecision:
        # 1. Sensitive-path floor
        for sensitive in self.cfg["sensitive_paths"]:
            if sensitive in task_path:
                strong_model = self.tier_to_model("strong")
                strong_effort = self.cfg["tiers"]["strong"]["min_effort"]
                if suggested_tier != "strong":
                    return PolicyDecision(
                        allowed=True,
                        selected_model=strong_model,
                        selected_effort=strong_effort,
                        rule="sensitive_path_floor",
                        reason=f"{sensitive} requires strong tier; engine suggested {suggested_tier}",
                    )
                return PolicyDecision(
                    allowed=True,
                    selected_model=strong_model,
                    selected_effort=strong_effort,
                    rule="sensitive_path_allowed",
                    reason=f"{sensitive} already on strong tier",
                )

        # 2. Cost ceiling
        if cost_so_far_usd >= self.cfg["cost_ceiling_per_task_usd"]:
            return PolicyDecision(
                allowed=False,
                selected_model=self.tier_to_model(suggested_tier),
                selected_effort=suggested_effort,
                rule="cost_ceiling",
                reason=f"cost_so_far={cost_so_far_usd:.4f} reached ceiling",
            )

        # 3. No-switch rules.
        #    The economic rule applies only to STEP-DOWNS. A step-up is driven
        #    by task-difficulty signals, not by cost-saving, so the cost ceiling
        #    is its guardrail, not the break-even horizon.
        ns = self.cfg["no_switch"]
        tier_order = {"cheap": 0, "mid": 1, "strong": 2}
        is_step_down = tier_order.get(suggested_tier, 0) < tier_order.get(current_tier, 0)

        if is_step_down and stay_usd is not None and switch_usd is not None \
                and break_even_calls is not None:
            if switch_usd > stay_usd and break_even_calls > ns["max_break_even_calls"]:
                return PolicyDecision(
                    allowed=False,
                    selected_model=self.tier_to_model(suggested_tier),
                    selected_effort=suggested_effort,
                    rule="no_switch_estimate_uneconomic",
                    reason=(
                        f"step-down; switch_usd={switch_usd:.5f} > stay_usd={stay_usd:.5f}, "
                        f"break_even={break_even_calls} > {ns['max_break_even_calls']}"
                    ),
                )
        elif stay_usd is None and cache_warm and prefix_tokens >= ns["warm_cache_prefix_heuristic_tokens"]:
            # No estimate available — fall back to the coarse heuristic.
            return PolicyDecision(
                allowed=False,
                selected_model=self.tier_to_model(suggested_tier),
                selected_effort=suggested_effort,
                rule="no_switch_warm_cache_heuristic",
                reason=f"warm cache on {prefix_tokens}-token prefix; heuristic only (no estimate given)",
            )

        # 4. Allowed-model check
        model = self.tier_to_model(suggested_tier)
        if model not in self.cfg["allowed_models"]:
            return PolicyDecision(
                allowed=False,
                selected_model=model,
                selected_effort=suggested_effort,
                rule="model_not_allowed",
                reason=f"{model} not in allowed list",
            )

        return PolicyDecision(
            allowed=True,
            selected_model=model,
            selected_effort=suggested_effort,
            rule="engine_recommendation_allowed",
            reason=f"tier={suggested_tier} accepted (current_tier={current_tier})",
        )