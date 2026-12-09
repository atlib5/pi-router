# The Routed Harness (pi-router)

A cache-aware model router for the Pi coding agent. This plugin decides, call by call, which model and reasoning effort handles the next piece of work, proving its savings against pinned baselines.

## Platform Versions
- **Pi Version:** `@earendil-works/pi-coding-agent` v1.7.0
- **Harbor Version:** v0.28.0
- **Agent Adapter:** Pi (integrated in Harbor)

## 1. Installation Command
To install the plugin into the pinned Pi version, run:
```bash
npm install -g @earendil-works/pi-coding-agent@1.7.0 && pip install -e . && cd plugin && npm install && npx tsc && cd ..
^X


