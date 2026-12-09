from dataclasses import dataclass

@dataclass
class CostEstimate:
    stay_usd: float
    switch_usd: float
    break_even_calls: int
    cache_warm: bool
    prefix_tokens: int

def _price(pricing, provider, model, key):
    return pricing["providers"][provider]["models"][model][key]

def estimate(
    prefix_tokens: int,
    output_tokens_assumed: int,
    current_provider: str,
    current_model: str,
    candidate_provider: str,
    candidate_model: str,
    cache_warm: bool,
    pricing: dict,
) -> CostEstimate:
    cur_in  = _price(pricing, current_provider, current_model, "input_per_mtok")
    cur_rd  = _price(pricing, current_provider, current_model, "cache_read_per_mtok")
    cur_out = _price(pricing, current_provider, current_model, "output_per_mtok")
    cand_wr  = _price(pricing, candidate_provider, candidate_model, "cache_write_per_mtok")
    cand_rd  = _price(pricing, candidate_provider, candidate_model, "cache_read_per_mtok")
    cand_out = _price(pricing, candidate_provider, candidate_model, "output_per_mtok")

    stay_input = (prefix_tokens * cur_rd if cache_warm else prefix_tokens * cur_in) / 1_000_000
    stay_output = output_tokens_assumed * cur_out / 1_000_000
    stay_usd = stay_input + stay_output

    switch_input  = prefix_tokens * cand_wr / 1_000_000
    switch_output = output_tokens_assumed * cand_out / 1_000_000
    switch_usd = switch_input + switch_output

    cheaper_per_call = (
        prefix_tokens * cand_rd / 1_000_000
        + output_tokens_assumed * cand_out / 1_000_000
    )
    premium = switch_usd - stay_usd
    if premium <= 0:
        break_even = 1
    elif stay_usd - cheaper_per_call <= 0:
        break_even = 999_999
    else:
        break_even = int(premium / (stay_usd - cheaper_per_call)) + 1

    return CostEstimate(
        stay_usd=round(stay_usd, 6),
        switch_usd=round(switch_usd, 6),
        break_even_calls=break_even,
        cache_warm=cache_warm,
        prefix_tokens=prefix_tokens,
    )