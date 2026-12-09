# POLICY.md

**Version:** 1.0.0  
**File:** `pi_router/policy/policy.yaml`

This policy is the final authority on model routing. The decision engine suggests a model based on session signals, but it is only advice. The policy can floor, override, or refuse a switch entirely.

## Allowed Models & Tiers
- **strong**: `gemini-2.5-pro` (Minimum effort: high)
- **mid**: `gemini-2.5-flash` (Minimum effort: medium)
- **cheap**: `groq-llama-3.1-8b-instant`, `groq-gpt-oss-120b` (Minimum effort: low)

## Floors & Ceilings
- **Sensitive Paths**: If the task touches `payments/` or `auth/`, the minimum tier is **strong**. The engine cannot push below this floor.
- **Cost Ceiling**: If `cost_so_far_usd >= $2.00`, no further switches are allowed. The router will stay on the current model until the task finishes.

## Switching Rules
- **No-Switch (Heuristic)**: If the cache is warm and the prefix is > 30,000 tokens, do not switch (this is the fallback if no cost estimate is provided).
- **No-Switch (Economic)**: If a switch is a *step-down* (going to a cheaper model) AND the switch cost is higher than the stay cost AND the break-even horizon is > 5 calls, the policy refuses the switch.
- **Step-Ups**: Step-ups (going to a stronger model) are governed only by the Cost Ceiling. The break-even rule does not apply to step-ups, because step-ups are made to fix correctness, not to save money.
