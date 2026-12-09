from dataclasses import dataclass

@dataclass
class EngineRecommendation:
    engine: str
    suggested_tier: str
    suggested_effort: str
    confidence: float
    inputs: dict
    explanation: str