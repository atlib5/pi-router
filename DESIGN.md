# DESIGN.md

Platform: Pi (@earendil-works/pi-coding-agent), run through Harbor with the adapter pi_router/harbor_pi.py. The plugin is plugin/router.ts, a TypeScript port of the Python policy, estimator and rule engine (Python cannot run inside the task container).

## Engines and shared interface
router.ts defines `Engine { name, recommend(signals) -> {tier, effort, confidence, explanation} }`. Engines are looked up by name (ROUTER_ENGINE), so they swap without touching the policy. Only `rule_engine_v1` (no LLM: failed bash commands, repeated edits to one path, turns without an edit) ran in the real runs. pi_router/engines/mock_llm_engine.py is a mock, is not used in any run, and is not a hosted engine (see KNOWN_GAPS.md).
The policy runs AFTER the engine. Its floors (sensitive paths, cost ceiling, allowed models, step-down wait, break-even rule, thought-signature rule) can override the engine, and nothing in the task text reaches the policy.

## Levels of routing
1. Between LLM calls (implemented): in the `turn_start` hook the plugin reads the signals, asks the engine, applies the policy and, if the answer changes, calls `await pi.setModel(model)`. Context: Pi's own, unmodified. The plugin does not rewrite the request.
2. Sub-tasks with a fresh context and a written spec (NOT implemented in the plugin). Python spec_builder.py and subtask_router.py exist, with no TypeScript port and no run behind them.

## Switch-cost model
`estimate()` in router.ts prices the next call from the prefix size, whether the cache is warm, and the candidate model's prices:
- stay = prefix x (cache_read if warm, else input) + assumed output x output price (current model);
- switch = prefix x cache_write + assumed output x output price (candidate);
- break-even calls = premium / (stay - cheaper per call on the candidate's cache read).
The estimate is logged in each decision record only when the candidate differs from the current model. "Warm" means the last call was less than cache_lifetime_seconds ago; those lifetimes are unverified placeholders. The warm flag disagreed with the provider-reported cacheRead in 7 of 77 Best decisions (copier, attempt2), so estimates can drift from reported usage.
Reference prices (2026-12-12, per 1M tokens): Hydrogen $1.50 in / $7.50 out / $0.075 cached; Nemotron $0.30 / $1.20 / $0.06 (OpenRouter paid listing, not NVIDIA's own price). Actual spend is $0 on the free tiers.

## What a switch loses
- Cache: a new model cannot read the old model's cache, so the first call after a switch pays the full input (or write) price.
- Thinking blocks: Pi drops another model's thinking blocks after a switch (from the brief; not separately measured here).
- Gemini thought signatures: Gemini requires a thought_signature on tool calls in history. After a switch into Gemini the history holds tool calls without a valid signature, and the request fails with HTTP 400. Seen in jobs/2026-12-12__13-06-34 (Gemini to Gemini) and in Best attempt1 (Nemotron to Hydrogen at turn 17). Policy rule 6 (v1.4.0) therefore blocks a switch into Google after another provider's tool calls. Consequence on this pool: Best cannot step up from Nemotron to Hydrogen mid-session, so it behaves like B.
- Compaction: Pi's compaction rewrites the prefix, which resets the provider cache. The plugin does not model it; no compaction occurred in any committed run (grep "compact" = 0).

## Does a model change take effect at the next LLM call?
Yes. How tested: forced switches (ROUTER_FORCE_TURN, test only) in two Harbor runs.
- jobs/2026-12-12__13-06-34: switch at turn 3; the turn-3 usage event reports the new model, then fails with the thought_signature 400.
- jobs/2026-12-12__13-19-12: Gemini to Groq gpt-oss-20b at turn 2; the turn-2 call ran on the new model and reported usage.
So `setModel` inside `turn_start` applies to the request of that same turn. Plugin load proof: router_trace.jsonl contains {"ev":"plugin_loaded"} (jobs/2026-12-12__12-58-59 and the Best runs).

## Quotas and pacing
Hydrogen free tier allows 20 requests/day/project (documented per-minute limit 5); one trial needs about 65 requests. A was run with 5 Gemini keys (one per project) rotated through plugin/pace.ts, with a 14 s gap between turns (logged as paced_ms in Best decisions and in pace.log). This throttle changes latency figures for Google calls and applies to A and Best.
Free-tier limits seen: OpenRouter 50 requests/day (spent), Groq 8000 tokens/min (Pi's first request is about 33K tokens), Mistral HTTP 402.
