import yaml
import os
import shutil
from pi_router.engines.rule_engine import RuleEngine
from pi_router.policy.engine import PolicyEngine
from pi_router.routing.session_router import SessionRouter, SessionState
from pi_router.routing.subtask_router import SubTaskRouter
from pi_router.routing.spec_builder import SubTaskSpec

# Clear old mock traces
if os.path.exists("traces/mock_heldout_run.jsonl"):
    os.remove("traces/mock_heldout_run.jsonl")

with open("pi_router/cost/pricing.yaml") as f:
    pricing = yaml.safe_load(f)
policy = PolicyEngine("pi_router/policy/policy.yaml")
engine = RuleEngine()

tasks = ["swe-001", "swe-002", "swe-003"]
for task in tasks:
    trace_path = f"traces/{task}.jsonl"
    if os.path.exists(trace_path): os.remove(trace_path)
    
    router = SessionRouter(policy, pricing, trace_path)
    sub_router = SubTaskRouter(policy, pricing, trace_path)

    # 1. Turn 1: Initial (stays cheap)
    s1 = SessionState(
        task_id=task, task_path="src/util.py",
        current_provider="groq", current_model="openai/gpt-oss-20b", current_effort="low",
        cache_warm=False, prefix_tokens=1500, output_tokens_assumed=500, cost_so_far_usd=0.0,
        signals={"failed_tests": 0, "repeated_region_edits": 0, "turns_without_progress": 0}
    )
    router.route(engine, s1)

    # 2. Turn 2: Test fails (steps up to mid)
    s2 = SessionState(
        task_id=task, task_path="src/util.py",
        current_provider="groq", current_model="openai/gpt-oss-20b", current_effort="low",
        cache_warm=True, prefix_tokens=2500, output_tokens_assumed=500, cost_so_far_usd=0.0001,
        signals={"failed_tests": 1, "repeated_region_edits": 0, "turns_without_progress": 0}
    )
    router.route(engine, s2)

    # 3. Sub-task: Fresh context
    spec = SubTaskSpec(
        objective="Add regression test.", files=["src/util.py"],
        constraints=["Use pytest"], dependencies=[],
        acceptance_criteria=["Test passes"], expected_deliverable="Patch",
        parent_context_summary="util.py failed."
    )
    sub_router.route(
        task_id=f"{task}-sub", parent_task_id=task,
        parent_state=s2, spec=spec, engine=engine, preferred_tier="mid"
    )

print("✅ Generated traces for swe-001, swe-002, swe-003")
