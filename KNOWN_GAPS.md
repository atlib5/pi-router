
## Policy values not enforced by the plugin (checked against plugin/router.ts)
- latency_target_seconds, warm_cache_prefix_heuristic_tokens and min_effort are in policy.yaml but plugin/router.ts never reads them. The plugin changes the model only, never the reasoning effort.
- The step_up section of policy.yaml is not read: the thresholds (failed test, 2 repeated edits, 3 turns without progress) are hard-coded in rule_engine_v1.
- The Python tests under pi_router/ and the Python policy engine may not match policy.yaml 1.4.0 (they were written for earlier versions).

## Platform finding: switching into Gemini after non-Gemini tool calls
In Best run jobs/2026-12-12__18-18-29 the step-up Nemotron -> Gemini 4 Hydrogen at turn 17 returned HTTP 400 "Function call is missing a thought_signature". Policy rule 6 (version 1.4.0) now blocks that switch, so Best cannot step up to Hydrogen mid-session on this pool. The plugin does not rewrite the request to add signatures.
- Confirmed: the pyinfra B and Best trials never started (docker compose stalled about 40 minutes, no container, no agent files); logged in runs/attempts.log. A was not run on pyinfra.

9. **Unpinned Pi Version:** Harbor's Pi adapter installed `@earendil-works/pi-coding-agent` via `@latest` during the container build. The version was not pinned to a specific semver in the adapter, which could lead to non-reproducible environments if a breaking change is pushed to the package.
