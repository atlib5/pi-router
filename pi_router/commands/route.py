import json
from collections import Counter
from pathlib import Path


def _fmt_usd(x: float) -> str:
    return f"${x:.4f}"


def _short_explanation(record: dict) -> str:
    engine = record.get("engine", "?")
    rule = record.get("policy_rule", "?")
    prev = record.get("previous_model", "?")
    sel = record.get("selected_model", "?")
    prev_tier = record.get("previous_tier", "?")
    stay = record.get("stay_estimate_usd", 0.0)
    swtch = record.get("switch_estimate_usd", 0.0)
    be = record.get("break_even_calls", 0)
    warm = "warm" if record.get("cache_warm") else "cold"
    prefix = record.get("prefix_tokens", 0)

    if prev == sel:
        action = f"stayed on {sel}"
    else:
        action = f"switched {prev} -> {sel}"

    return (
        f"[{record.get('routing_level','?')}] {action}\n"
        f"  why: engine {engine} recommended; policy rule '{rule}'\n"
        f"  cost: stay {_fmt_usd(stay)} vs switch {_fmt_usd(swtch)} "
        f"on a {warm} {prefix}-token prefix; break-even after {be} call(s)\n"
        f"  tier: {prev_tier} -> {record.get('selected_effort','?')}"
    )


def route_command(trace_path: str, n: int = 5) -> str:
    """Plain-language explanation of the last n decisions. Used by /route."""
    path = Path(trace_path)
    if not path.exists() or path.stat().st_size == 0:
        return "No routing decisions recorded yet."

    lines = path.read_text(encoding="utf-8").splitlines()
    recent = [json.loads(line) for line in lines if line.strip()][-n:]

    if not recent:
        return "No routing decisions recorded yet."

    header = f"Last {len(recent)} routing decision(s):\n"
    body = "\n\n".join(_short_explanation(r) for r in recent)
    return header + "\n" + body


def route_receipt(trace_path: str, pinned_a_model: str, pinned_a_prices: dict) -> str:
    """End-of-task receipt. Reads the whole trace and summarises it.

    `pinned_a_prices` is the per-MTok price for the baseline A model
    (input / output / cache_read). Used for the 'staying pinned' estimate,
    which is clearly labelled as an ESTIMATE because we do not know the
    exact cache state A would have hit at each call."""
    path = Path(trace_path)
    if not path.exists() or path.stat().st_size == 0:
        return "No routing decisions recorded yet; no receipt to produce."

    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    model_mix = Counter(r.get("selected_model") for r in records)
    switches = sum(1 for r in records if r.get("previous_model") != r.get("selected_model"))
    decisions = len(records)

    actual_cost = sum((r.get("actual_cost_usd") or 0.0) for r in records)
    actual_cached = sum((r.get("actual_cached_tokens") or 0) for r in records)
    actual_uncached = sum((r.get("actual_uncached_tokens") or 0) for r in records)
    total_input = actual_cached + actual_uncached
    cache_hit = (actual_cached / total_input) if total_input else 0.0

    # Shadow cost of staying pinned to A's model: if every call had gone to
    # A's model at A's prices, using the recorded prefix size and cache state.
    # This is an ESTIMATE: it assumes the same prefixes and cache states would
    # have occurred on A, which may not be exactly true.
    pinned_estimate = 0.0
    for r in records:
        prefix = r.get("prefix_tokens", 0)
        cache = r.get("actual_cached_tokens") or 0
        uncached = max(prefix - cache, 0)
        out = r.get("actual_output_tokens") or 0
        pinned_estimate += (
            cache * pinned_a_prices["cache_read_per_mtok"] / 1_000_000
            + uncached * pinned_a_prices["input_per_mtok"] / 1_000_000
            + out * pinned_a_prices["output_per_mtok"] / 1_000_000
        )

    lines = [
        "Route receipt",
        "=============",
        f"Decisions: {decisions}",
        f"Switches:  {switches}",
        "Model mix:",
    ]
    for model, count in model_mix.most_common():
        lines.append(f"  {model}: {count}")

    lines += [
        "",
        f"Actual cost: {_fmt_usd(actual_cost)}",
        f"Cache hit rate: {cache_hit:.1%} "
        f"({actual_cached} cached / {total_input} input tokens)",
        "",
        f"ESTIMATE — if every call had stayed pinned to {pinned_a_model}:",
        f"  {_fmt_usd(pinned_estimate)}",
        "  (estimate: assumes the same prefixes and cache states would have occurred on A)",
    ]
    return "\n".join(lines)