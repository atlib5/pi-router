import json, uuid, datetime

# Fields the caller MUST supply. The logger generates decision_id and
# timestamp_utc itself, so those are not in this list.
CALLER_REQUIRED_FIELDS = [
    "task_id", "routing_level", "engine",
    "engine_inputs", "engine_recommendation", "engine_confidence",
    "policy_version", "policy_rule",
    "previous_model", "selected_model", "selected_effort",
    "stay_estimate_usd", "switch_estimate_usd", "break_even_calls",
    "cache_warm", "prefix_tokens",
]

def write_decision(path: str, record: dict) -> None:
    record = dict(record)
    # 1. Auto-generated / optional fields first
    record.setdefault("decision_id", str(uuid.uuid4()))
    record.setdefault(
    "timestamp_utc",
    datetime.datetime.now(datetime.timezone.utc).isoformat(),
)
    record.setdefault("actual_cached_tokens", None)
    record.setdefault("actual_uncached_tokens", None)
    record.setdefault("actual_output_tokens", None)
    record.setdefault("actual_cost_usd", None)
    record.setdefault("task_outcome", None)

    # 2. Then verify the caller supplied everything the decision logic requires
    missing = [f for f in CALLER_REQUIRED_FIELDS if f not in record]
    if missing:
        raise ValueError(f"decision record missing fields: {missing}")

    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True) + "\n")

def read_decisions(path: str) -> list:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]