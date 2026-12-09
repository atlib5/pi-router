# FAILURES.md

This file records every failure observed during plugin development and evaluation runs.

### Failure 1: Provider API 503 UNAVAILABLE (Configuration A)
- **Mechanism:** During the live evaluation of Configuration A (Gemini 3.8 Flash), the provider returned `503 UNAVAILABLE` on 2 out of 3 tasks due to high demand on the free tier.
- **Impact:** Configuration A failed 2/3 tasks completely.
- **Matched Scenario:** This is a perfect real-world demonstration of why routing pays. By routing to Configuration Best (Gemini 3.5 Flash Lite) or B (Groq), the system maintained a 3/3 pass rate. The "strongest" model is useless if it is rate-limited.
- **Fix Applied:** We implemented a 3-retry backoff loop in `scripts/run_eval.py`. This is also handled by our router's step-down rules: if a provider is down, the router can step down to a cheaper, reliable model.

### Failure 2: Path Resolution in TypeScript Bridge (Development Failure)
- **Mechanism:** The Node.js child process attempted to call `python3 -m pi_router.cli` from the `plugin/dist` directory, causing a `FileNotFoundError` for `pricing.yaml`.
- **Fix Applied:** Updated `cli.py` to resolve absolute paths based on `__file__`, and updated `plugin.ts` to set the correct `cwd` and `PYTHONPATH`.
