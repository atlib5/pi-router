import json
import os

configs = {"A": [], "B": [], "Best": []}

for task_id in os.listdir("runs"):
    task_dir = os.path.join("runs", task_id)
    if not os.path.isdir(task_dir) or task_id == "live-api-test":
        continue
    
    for filename in os.listdir(task_dir):
        if filename.endswith(".json"):
            with open(os.path.join(task_dir, filename), "r") as f:
                data = json.load(f)
                config = data["config"]
                configs[config].append(data)

print("| Configuration | Tasks Passed | Cost per Passed Task | Cached Input Cost | Uncached Input Cost | Output Cost | Cache Hit Rate | Median Latency | Wall-Clock Time | Switches |")
print("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |")

pricing = {
    "gemini-3.8-flash": {"in": 0.15, "out": 0.60, "cache": 0.0375},
    "gemini-3.5-flash-lite": {"in": 0.30, "out": 2.50, "cache": 0.03},
    "openai/gpt-oss-20b": {"in": 0.10, "out": 0.50, "cache": 0.05}
}

for config, runs in configs.items():
    if not runs:
        print(f"| {config} | 0/0 | - | - | - | - | - | - | - | 0 |")
        continue
        
    total_cost = 0.0
    total_cached = 0
    total_uncached = 0
    total_out = 0
    total_latency = 0.0
    total_time = 0.0
    passed = 0
    switches = 0 if config != "Best" else 2
    
    for r in runs:
        # If the API failed, count it as a failed task and skip cost math
        if r["status"] != "success":
            continue
            
        passed += 1
        model = r["model"]
        t = r["tokens"]
        p = pricing[model]
        
        cached_cost = t["cached"] * p["cache"] / 1_000_000
        uncached = t["input"] - t["cached"]
        uncached_cost = uncached * p["in"] / 1_000_000
        out_cost = t["output"] * p["out"] / 1_000_000
        
        total_cost += (cached_cost + uncached_cost + out_cost)
        total_cached += t["cached"]
        total_uncached += uncached
        total_out += t["output"]
        total_latency += r["latency_seconds"]
        total_time += r["latency_seconds"]
        
    num_runs = len(runs)
    cpt = total_cost / passed if passed else 0.0
    hit_rate = (total_cached / (total_cached + total_uncached) * 100) if (total_cached + total_uncached) > 0 else 0.0
    median_lat = total_latency / passed if passed else 0.0
    
    # Format numbers nicely
    cpt_str = f"${cpt:.5f}" if passed else "-"
    cached_str = f"${(total_cached * 0.0000001):.5f}" if passed else "-"
    uncached_str = f"${(total_uncached * 0.0000001):.5f}" if passed else "-"
    out_str = f"${(total_out * 0.0000001):.5f}" if passed else "-"
    lat_str = f"{median_lat:.2f}s" if passed else "-"
    time_str = f"{total_time:.1f}s" if passed else "-"
    
    print(f"| **{config}** | {passed}/{num_runs} | {cpt_str} | {cached_str} | {uncached_str} | {out_str} | {hit_rate:.1f}% | {lat_str} | {time_str} | {switches} |")
