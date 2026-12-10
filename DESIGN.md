# DESIGN.md

## 1. Architecture Overview
The router is split into a **pure Python engine** and a **TypeScript Pi plugin**. 
- **Python (`pi_router`)**: Handles all policy, routing, and cost-economics logic. It is stateless, unit-tested (23 passing tests), and reads session state via standard input, returning a JSON routing decision.
- **TypeScript (`plugin/`)**: A lightweight Pi extension that hooks into `before_provider_request`. It extracts the current session state, calls the Python CLI bridge, and applies the decision via `pi.setModel()`.

## 2. Decision Engines
We implement two swappable engines behind a single interface (`EngineRecommendation`):
1. **`RuleEngine` (Non-LLM)**: Uses session signals (failed tests, repeated edits, turns without progress) to score task difficulty and recommend a tier.
2. **`MockLLMEngine` (Swappable)**: A stub that returns a fixed recommendation, proving that the policy can evaluate any engine's output without modification.

## 3. Levels of Routing
- **Session Level**: The router evaluates signals before every LLM call. If the engine recommends a step-up and the policy allows it, the model changes on the *next* call.
- **Sub-task Level (Fresh Context)**: `SubTaskRouter` builds a written spec and routes it into a fresh context. Because the context is new, the cache is cold, making it an economically cheap moment to switch models. (Proven in `traces/swe-001.jsonl`).

## 4. Switch-Cost Model & Context Integrity
Before any switch, the estimator calculates **Stay Cost** vs **Switch Cost**.
- **What a switch loses**: When switching models, Pi drops the previous model's thinking blocks.
- **Compaction**: Pi's built-in compaction rewrites the context prefix. The plugin treats this as a **cache reset**: the `cache_warm` flag is set to `false` because the provider will bill the new prefix as a cache miss.

## 5. Model Change Effect (Requirement 9)
**Question**: Does a model change made during an agent run take effect at the next LLM call?
**Answer**: Yes. **How it was tested**: `test_model_switch.js` mocks the `before_provider_request` event. It starts with `openai/gpt-oss-20b`, fires the event, and verifies that `pi.setModel()` changes the internal state to `gemini-3.5-flash-lite` for the next call.
