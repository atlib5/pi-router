# POLICY.md — Routing policy, version 1.4.0

File: `pi_router/policy/policy.yaml`. This page describes it in plain words. The policy decides; the engines only advise. Nothing in the task text can push the choice below a floor.

## The two models
| Tier | Model | Provider | Used for |
|---|---|---|---|
| cheap, mid | nvidia/nemotron-3-ultra-550b-a55b | NVIDIA NIM (free) | everyday steps |
| strong | gemini-4-hydrogen | Google (free tier) | hard steps, sensitive paths |

Only these two models are allowed. If an engine names any other model, the policy refuses it (rule `model_not_allowed`).

## The rules, and why each one exists
1. **Sensitive paths need the strong model.** If the file being worked on is under `payments/` or `auth/`, the strong model is used, whatever the engine says. Why: mistakes in payment and login code cost the most. *Enforced in code.*
2. **Cost ceiling: $2.00 per task.** Once the task has spent that much (at the reference prices), the policy stops switching and the current model stays. Why: a runaway task must not grow the bill. *Enforced in code.*
3. **Step up when the session shows trouble.** A failed command, the same file edited again and again, or 3 turns with no edit each push the engine toward a stronger model. Why: a task that looked easy can turn hard. *Enforced in the engine (`rule_engine_v1`); the thresholds are written in the engine code, not read from the policy file.*
4. **Step down only after 2 clean commands in a row.** Going back to the cheap model needs 2 consecutive successful commands. Why: stops flip-flopping after one lucky success. *Enforced in code.*
5. **Do not switch when it does not pay.** Before any step-down, the plugin estimates the next call if it stays and if it switches. If switching is dearer and would take more than 5 calls to pay back, it stays. Why: a new model cannot read the old model's cache, so a switch can make the next call several times dearer. *Enforced in code.*
6. **Do not switch into Google after another provider's tool calls.** Gemini rejects a conversation whose earlier tool calls have no Gemini "thought signature" (HTTP 400, seen in a run). So the plugin refuses that switch and logs it. Why: a switch that breaks the task is worse than staying. *Enforced in code (rule `no_switch_thought_signature`). This also blocks the sensitive-path floor in that one situation, and the record says so (`sensitive_path_floor_blocked_thought_signature`).*

## Values in the policy file that the plugin does NOT enforce
- `latency_target_seconds: 120` is recorded but the plugin does not check it.
- `warm_cache_prefix_heuristic_tokens: 30000` is recorded but not used.
- `min_effort` per tier (low, medium, high) is recorded but the plugin never changes reasoning effort, only the model.
- The `step_up` entries in the policy file are not read by the plugin (see rule 3).

These are listed in KNOWN_GAPS.md.

## How an engineer turns it off
Type `/route off` in Pi. Routing stops and Pi is pinned to the strong model. `/route on` turns it back on. `/route` alone explains the latest decision.

## Changing the policy
Change the file, raise the version number, and check the change against the saved decision records in `traces/`.

Version history: 1.2.0 first pool; 1.3.0 Nemotron id changed to the NVIDIA NIM route; 1.4.0 added the thought-signature rule.
