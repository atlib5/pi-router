import yaml
from pi_router.cost.estimator import estimate

def load():
    with open("pi_router/cost/pricing.yaml") as f:
        return yaml.safe_load(f)

# Synthetic prices shaped like the brief's illustrative example:
# the candidate is 1/5 the frontier price, and its cache-write (1.25x its
# input) exceeds the frontier's cache-read (0.05x its input). Under these
# prices, a warm switch is genuinely 5x dearer on the same call.
BRIEF_SHAPED_PRICING = {
    "providers": {
        "frontier": {"models": {"strong": {
            "input_per_mtok": 1.25, "output_per_mtok": 10.00,
            "cache_read_per_mtok": 0.0625, "cache_write_per_mtok": 1.5625,
            "cache_lifetime_seconds": 3600}}},
        "cheap": {"models": {"cand": {
            "input_per_mtok": 0.25, "output_per_mtok": 2.00,
            "cache_read_per_mtok": 0.0125, "cache_write_per_mtok": 0.3125,
            "cache_lifetime_seconds": 3600}}},
    }
}

def test_warm_switch_costs_more_when_candidate_write_exceeds_current_read():
    """The brief's mechanism, verified on prices shaped like the brief."""
    e = estimate(
        prefix_tokens=60_000, output_tokens_assumed=500,
        current_provider="frontier", current_model="strong",
        candidate_provider="cheap", candidate_model="cand",
        cache_warm=True, pricing=BRIEF_SHAPED_PRICING,
    )
    assert e.switch_usd > e.stay_usd
    assert e.break_even_calls >= 2

def test_cold_switch_is_cheaper_immediately():
    p = load()
    e = estimate(
        prefix_tokens=60_000, output_tokens_assumed=500,
        current_provider="gemini", current_model="gemini-2.5-pro",
        candidate_provider="groq", candidate_model="groq-llama-3.1-8b-instant",
        cache_warm=False, pricing=p,
    )
    assert e.switch_usd < e.stay_usd
    assert e.break_even_calls == 1

def test_warm_switch_is_cheaper_for_our_actual_pool():
    """On our real prices, Groq's cache-write (0.05/Mtok) is far below
    Gemini Pro's cache-read (0.3125/Mtok), so even a warm switch is cheaper
    on this call. This documents the actual pool behavior and is the reason
    the policy uses an estimate-driven rule, not a blanket warm-cache rule."""
    p = load()
    e = estimate(
        prefix_tokens=60_000, output_tokens_assumed=500,
        current_provider="gemini", current_model="gemini-2.5-pro",
        candidate_provider="groq", candidate_model="groq-llama-3.1-8b-instant",
        cache_warm=True, pricing=p,
    )
    assert e.switch_usd < e.stay_usd
    assert e.break_even_calls == 1