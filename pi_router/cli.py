import sys
import json
import yaml
import os
from pi_router.engines.rule_engine import RuleEngine
from pi_router.policy.engine import PolicyEngine
from pi_router.routing.session_router import SessionRouter, SessionState

# CURRENT_DIR is /pi-router/pi_router
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
# PROJECT_ROOT is /pi-router
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)

PRICING_PATH = os.path.join(CURRENT_DIR, "cost", "pricing.yaml")
POLICY_PATH = os.path.join(CURRENT_DIR, "policy", "policy.yaml")

def main():
    try:
        input_data = sys.stdin.read()
        state_json = json.loads(input_data)
    except Exception as e:
        print(json.dumps({"error": f"Failed to parse input: {e}"}))
        sys.exit(1)

    with open(PRICING_PATH) as f:
        pricing = yaml.safe_load(f)
    policy = PolicyEngine(POLICY_PATH)

    # Resolve trace path relative to PROJECT_ROOT
    trace_file = state_json.get("trace_path", "traces/pi_session.jsonl")
    if not os.path.isabs(trace_file):
        trace_file = os.path.join(PROJECT_ROOT, trace_file)
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(trace_file), exist_ok=True)

    state = SessionState(
        task_id=state_json.get("task_id", "unknown"),
        task_path=state_json.get("task_path", ""),
        current_provider=state_json.get("current_provider", "gemini"),
        current_model=state_json.get("current_model", "gemini-2.5-flash"),
        current_effort=state_json.get("current_effort", "medium"),
        cache_warm=state_json.get("cache_warm", False),
        prefix_tokens=state_json.get("prefix_tokens", 0),
        output_tokens_assumed=state_json.get("output_tokens_assumed", 500),
        cost_so_far_usd=state_json.get("cost_so_far_usd", 0.0),
        signals=state_json.get("signals", {})
    )

    router = SessionRouter(policy, pricing, trace_path=trace_file)
    decision = router.route(RuleEngine(), state)

    output = {
        "provider": decision.provider,
        "model": decision.model,
        "effort": decision.effort,
        "policy_rule": decision.policy_rule,
        "reason": decision.policy_reason
    }
    print(json.dumps(output))

if __name__ == "__main__":
    main()
