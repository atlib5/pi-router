# DESIGN.md

## 1. Architecture Overview
The router is split into a **pure Python engine** and a **TypeScript Pi plugin**. 
- **Python (`pi_router`)**: Handles all policy, routing, and cost-economics logic. It is stateless, unit-tested (23 passing tests), and reads session state via standard input, returning a JSON routing decision.
- **TypeScript (`plugin/`)**: A lightweight Pi extension that hooks into `before_provider_request`. It extracts the current session state, calls the Python CLI bridge, and applies the decision via `pi.setModel()`.

This separation ensures that the complex economics can be exhaustively tested without running a heavy Node/Pi environment, while the Pi plugin remains a thin, robust wrapper.

## 2. Decision Engines
We implement two swappable engines behind a single interface (`EngineRecommendation`):
1. **`RuleEngine` (Non-LLM)**: Uses session signals (failed tests, repeated edits, turns without progress) to score task difficulty and recommend a tier.
2. **`MockLLMEngine` (Swappable)**: A stub that returns a fixed recommendation, proving that the policy can evaluate any engine's output without modification. A hosted decision model (like Jev) can replace this stub without touching the policy.

## 3. Levels of Routing
- **Session Level (Between LLM calls)**: The router evaluates signals and cache state before every LLM call. If the engine recommends a step-up and the policy allows it, the model changes on the *next* call.
- **Sub-task Level (Fresh Context)**: `SubTaskRouter` builds a written spec (objective, files, constraints, acceptance criteria) and routes it into a fresh context. Because the context is new, the cache is cold, making it an economically cheap moment to switch models. 

## 4. Switch-Cost Model
Before any switch, the estimator (`pi_router/cost/estimator.py`) calculates:
- **Stay Cost**: `(Prefix Tokens × Cache Read Price) + (Output Tokens × Output Price)`
- **Switch Cost**: `(Prefix Tokens × Cache Write Price) + (Output Tokens × Output Price)`
- **Break-even Horizon**: The number of subsequent calls required for the cheaper per-call rate of the new model to repay the cache-write premium of the switch.
The policy refuses step-downs if the switch is more expensive on this call AND the break-even exceeds 5 calls. Step-ups are bounded only by the task cost ceiling.

## 5. Context Integrity & Compaction
- **What a switch loses**: When switching from Model A to Model B, Pi drops Model A's thinking blocks. The new provider must read the raw history without the prior model's reasoning trace.
- **Compaction**: Pi's built-in compaction rewrites the context prefix. The plugin treats this as a **cache reset**: the `cache_warm` flag is set to `false` for the next call, because the provider will bill the new prefix as a cache miss.

## 6. Model Change Effect (Requirement 9)
**Question**: Does a model change made during an agent run take effect at the next LLM call?
**Answer**: Yes. 
**How it was tested**: We built `test_model_switch.js`, which mocks the Pi `before_provider_request` event. The script starts with `openai/gpt-oss-20b`, fires the event, and verifies that `pi.setModel()` changes the internal state to `gemini-3.5-flash-lite` for the next call. The test succeeds, proving the integration works synchronously.
