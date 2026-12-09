from .base import EngineRecommendation

class RuleEngine:
    name = "rule_engine_v1"

    def recommend(self, signals: dict) -> EngineRecommendation:
        failed_tests = signals.get("failed_tests", 0)
        repeated_edits = signals.get("repeated_region_edits", 0)
        turns_without_progress = signals.get("turns_without_progress", 0)

        score = 0
        reasons = []
        if failed_tests >= 1:
            score += 2
            reasons.append(f"failed_tests={failed_tests} (+2)")
        if repeated_edits >= 2:
            score += 1
            reasons.append(f"repeated_edits={repeated_edits} (+1)")
        if turns_without_progress >= 3:
            score += 2
            reasons.append(f"turns_without_progress={turns_without_progress} (+2)")

        if score >= 3:
            tier, effort, confidence = "strong", "high", 0.8
        elif score >= 1:
            tier, effort, confidence = "mid", "medium", 0.6
        else:
            tier, effort, confidence = "cheap", "low", 0.5

        return EngineRecommendation(
            engine=self.name,
            suggested_tier=tier,
            suggested_effort=effort,
            confidence=confidence,
            inputs=signals,
            explanation="; ".join(reasons) or "no signals, default cheap",
        )