from .base import EngineRecommendation

class MockLLMEngine:
    """Same interface as RuleEngine. Returns a fixed recommendation.
    Used to prove that policy works with any engine that follows the interface."""
    name = "mock_llm_engine_v1"

    def __init__(self, fixed_tier="mid"):
        self.fixed_tier = fixed_tier

    def recommend(self, signals: dict) -> EngineRecommendation:
        effort = {"strong": "high", "mid": "medium", "cheap": "low"}[self.fixed_tier]
        return EngineRecommendation(
            engine=self.name,
            suggested_tier=self.fixed_tier,
            suggested_effort=effort,
            confidence=0.5,
            inputs=signals,
            explanation=f"fixed tier {self.fixed_tier} (mock)",
        )