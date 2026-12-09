# FAILURES.md

This file records every failure of the plugin observed during development and runs, matched to scenarios where applicable.

### Failure 1: Path Resolution in TypeScript Bridge (Development Failure)
- **Mechanism:** The Node.js child process attempted to call `python3 -m pi_router.cli` from the `plugin/dist` directory, causing a `FileNotFoundError` for `pricing.yaml`.
- **Fix Applied:** Updated `cli.py` to resolve absolute paths based on `__file__`, and updated `plugin.ts` to set the correct `cwd` and `PYTHONPATH`.
- **Matched Scenario:** None (development iteration).

### Failure 2: Sim Hours Platform Outage (Interim Failure)
- **Mechanism:** The Sim Hours backend threw an `AttributeError` and queue failures during the Interim admission checks.
- **Impact:** Prevented the admission of Scenarios 2 and 3 before the interim deadline.
- **Matched Scenario:** This was an infrastructure failure, not a plugin failure, but is recorded for completeness.
