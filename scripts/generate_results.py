import json
import os
import statistics
from collections import defaultdict

def analyze_traces(trace_dir="traces"):
    """Reads JSONL traces and computes the figures required by the brief."""
    if not os.path.exists(trace_dir):
        print(f"No trace directory found at {trace_dir}")
        return

    configs = {"A": [], "B": [], "Best": []}
    
    # In a real run, you'd parse Harbor's output. Here we aggregate from traces.
    for filename in os.listdir(trace_dir):
        if not filename.endswith(".jsonl"):
            continue
        
        with open(os.path.join(trace_dir, filename), "r") as f:
            for line in f:
                if not line.strip():
                    continue
                record = json.loads(line)
                
                # We assume the trace filename or task_id indicates the config
                config = record.get("config", "Best") # Default to Best for our mock
                
                if config in configs:
                    configs[config].append(record)

    print("| Configuration | Decisions | Switches | Cache Hit Rate | Total Cost (USD) |")
    print("| :--- | :--- | :--- | :--- | :--- |")
    
    for config, records in configs.items():
        if not records:
            print(f"| {config} | 0 | 0 | 0% | $0.0000 |")
            continue
            
        switches = sum(1 for r in records if r.get("previous_model") != r.get("selected_model"))
        total_cost = sum((r.get("actual_cost_usd") or 0.0) for r in records)
        
        cached = sum((r.get("actual_cached_tokens") or 0) for r in records)
        uncached = sum((r.get("actual_uncached_tokens") or 0) for r in records)
        total_in = cached + uncached
        cache_hit = (cached / total_in * 100) if total_in > 0 else 0.0
        
        print(f"| {config} | {len(records)} | {switches} | {cache_hit:.1f}% | ${total_cost:.4f} |")

if __name__ == "__main__":
    analyze_traces()
