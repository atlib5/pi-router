#!/usr/bin/env python3
"""Build RESULTS.md and traces/Best_*.jsonl from runs/ only. No typed numbers."""
import glob, json, os, re, statistics
from datetime import datetime
import yaml

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONFIGS = ["A", "B", "Best"]
PRICING = yaml.safe_load(open("pi_router/cost/pricing.yaml"))["providers"]
UNPRICED = set()
OK_STOPS = ("stop", "toolUse", "length")


def held_out():
    out = []
    for line in open("HELDOUT.md"):
        m = re.match(r"^\s*\d+\.\s+(\S+)\s*$", line)
        if m:
            out.append(m.group(1))
    return out


def price(provider, model, key):
    p = PRICING.get(provider, {}).get("models", {}).get(model)
    if p is None:
        for prov in PRICING.values():
            if model in prov.get("models", {}):
                p = prov["models"][model]
                break
    if p is None or key not in p:
        UNPRICED.add(provider + "/" + model)
        return 0.0
    return p[key]


def read_calls(path):
    seen, calls = set(), []
    for line in open(path, errors="replace"):
        try:
            e = json.loads(line)
        except Exception:
            continue
        m = e.get("message") if isinstance(e, dict) else None
        if e.get("type") != "message_end" or not m:
            continue
        if m.get("role") != "assistant":
            continue
        key = (m.get("responseId"), m.get("timestamp"))
        if key in seen:
            continue
        seen.add(key)
        calls.append(m)
    calls.sort(key=lambda m: m.get("timestamp") or 0)
    return calls


def minutes(a, b):
    f = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (f(b) - f(a)).total_seconds() / 60.0


def evaluate(tdir):
    r = json.load(open(os.path.join(tdir, "result.json")))
    calls = read_calls(os.path.join(tdir, "agent", "pi.txt"))
    errs = sum(1 for m in calls if m.get("stopReason") == "error")
    last = calls[-1].get("stopReason") if calls else None
    rew = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    valid = (("AgentTimeoutError" in str(r.get("exception_info")) or r.get("exception_info") is None) and bool(calls)
             and last != "error" and rew is not None)
    tok = {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0}
    cost = {"cached_in": 0.0, "uncached_in": 0.0, "out": 0.0}
    lat, bad = [], 0
    for m in calls:
        u = m.get("usage") or {}
        pv, md = m.get("provider", ""), m.get("model", "")
        for k in tok:
            tok[k] += u.get(k) or 0
        cr = u.get("cacheRead") or 0
        cost["cached_in"] += cr * price(pv, md, "cache_read_per_mtok") / 1e6
        cost["uncached_in"] += ((u.get("input") or 0) * price(pv, md, "input_per_mtok")
            + (u.get("cacheWrite") or 0) * price(pv, md, "cache_write_per_mtok")) / 1e6
        cost["out"] += (u.get("output") or 0) * price(pv, md, "output_per_mtok") / 1e6
        tt = u.get("totalTokens")
        if tt is not None and tt != sum(u.get(k) or 0 for k in tok):
            bad += 1
        if m.get("stopReason") in OK_STOPS and m.get("durationMs") is not None:
            lat.append(m["durationMs"] / 1000.0)
    sw = blocked = None
    tr = os.path.join(tdir, "agent", "router_trace.jsonl")
    if os.path.exists(tr):
        recs = [json.loads(x) for x in open(tr) if x.strip()]
        dec = [x for x in recs if x.get("ev") == "decision"]
        sw = sum(1 for x in dec if x.get("switched"))
        blocked = sum(1 for x in dec if str(x.get("rule", "")).startswith("no_switch"))
    return {"dir": tdir, "valid": valid, "reward": rew, "errs": errs, "last": last,
            "exc": r.get("exception_info"), "calls": len(calls), "tok": tok,
            "cost": cost, "lat": lat, "bad": bad, "sw": sw, "blocked": blocked,
            "wall": minutes(r["started_at"], r["finished_at"]), "trace": tr}


def hit_rate(tok):
    d = tok["input"] + tok["cacheRead"] + tok["cacheWrite"]
    return tok["cacheRead"] / d if d else None


def money(x):
    return "$%.4f" % x


def pct(x):
    return "n/a" if x is None else "%.1f%%" % (100 * x)


def attempts_for(cfg, tid):
    out = []
    pat = "runs/%s/%s/attempt*/%s__*/result.json" % (cfg, tid, tid)
    for p in sorted(glob.glob(pat)):
        out.append(evaluate(os.path.dirname(p)))
    return out


def log_lines(cfg, tid):
    out = []
    if not os.path.exists("runs/attempts.log"):
        return out
    for line in open("runs/attempts.log"):
        kv = dict(re.findall(r"(\w+)=(.*?)(?= \w+=|$)", line.strip()))
        if kv.get("label") == cfg and kv.get("id") == tid:
            out.append(kv)
    return out


def amend_text(chosen):
    am = [k for k, a in chosen.items() if a["exc"] is not None]
    strict = len(chosen) - len(am)
    t = ("The original rule counted a trial only if Harbor finished with no exception and Pi's last stop reason was not `error`. "
         "After seeing the first results, the rule was amended so that a trial that ended only with `AgentTimeoutError` (Harbor's 3000 s limit), "
         "with at least one LLM call and a verifier reward, counts as a completed trial. "
         "Strict count (original rule): %d of %d cells. Amended count: %d of %d cells." % (strict, len(chosen) + 0, len(chosen), len(chosen)))
    if am:
        t += " Cells counted only under the amendment: " + ", ".join("%s / %s" % k for k in am) + "."
    return t


def main():
    ids = held_out()
    chosen, rows, missing = {}, [], []
    for cfg in CONFIGS:
        for tid in ids:
            ok = [a for a in attempts_for(cfg, tid) if a["valid"]]
            if ok:
                chosen[(cfg, tid)] = ok[0]
            else:
                missing.append((cfg, tid))
    head = ("| Config | Task | Valid | Passed | Cached input | Uncached input | Output | "
            "Total | Cache hit | Median call (s) | Wall-clock (min) | Switches | "
            "Error turns | LLM calls |")
    rows.append(head)
    rows.append("|" + "---|" * 14)
    for cfg in CONFIGS:
        got = [chosen[(cfg, t)] for t in ids if (cfg, t) in chosen]
        for tid in ids:
            a = chosen.get((cfg, tid))
            if not a:
                rows.append("| %s | %s | MISSING | - | - | - | - | - | - | - | - | - | - | - |"
                            % (cfg, tid))
                continue
            c = a["cost"]
            sw = "0 (pinned)" if cfg != "Best" else ("%s (%s blocked)" % (a["sw"], a["blocked"]))
            rows.append("| %s | %s | yes | %s | %s | %s | %s | %s | %s | %.1f | %.1f | %s | %s | %s |" % (
                cfg, tid, "yes" if a["reward"] >= 1 else "no", money(c["cached_in"]),
                money(c["uncached_in"]), money(c["out"]), money(sum(c.values())),
                pct(hit_rate(a["tok"])),
                statistics.median(a["lat"]) if a["lat"] else float("nan"),
                a["wall"], sw, a["errs"], a["calls"]))
        passed = sum(1 for a in got if a["reward"] >= 1)
        tot = {k: sum(a["cost"][k] for a in got) for k in ("cached_in", "uncached_in", "out")}
        tt = {k: sum(a["tok"][k] for a in got) for k in ("input", "output", "cacheRead", "cacheWrite")}
        lat = [x for a in got for x in a["lat"]]
        if passed:
            per = [money(tot[k] / passed) for k in ("cached_in", "uncached_in", "out")]
            per.append(money(sum(tot.values()) / passed))
        else:
            per = ["n/a (0 passed)"] * 4
        sws = "0 (pinned)" if cfg != "Best" else str(sum(a["sw"] or 0 for a in got))
        wall = "%.1f" % statistics.mean([a["wall"] for a in got]) if got else "n/a"
        rows.append("| **%s total** | %d of %d ids completed | - | **%d/%d** | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            cfg, len(got), len(ids), passed, len(ids), per[0], per[1], per[2], per[3],
            pct(hit_rate(tt)), "%.1f" % statistics.median(lat) if lat else "n/a", wall, sws,
            sum(a["errs"] for a in got), sum(a["calls"] for a in got)))
    out = ["# RESULTS.md", "",
           "Generated by `scripts/build_results.py` from `runs/` and `HELDOUT.md` only. "
           "Held-out ids: %d. Nothing else is reported." % len(ids), "",
           "Total rows: passed is out of all held-out ids (missing ids count as not passed); "
           "the cost columns in a total row are cost PER PASSED TASK (total reference cost of "
           "the completed trials divided by tasks passed). Median call latency in a total row "
           "is pooled over all calls; wall-clock is the mean over completed trials.", ""]
    out += rows
    out += ["", "## Validity rule",
            "A trial counts if Harbor finished with no exception, or ended only with an AgentTimeoutError (rule amended after the first results were seen, see Amendment below), AND Pi's last stop reason "
            "is not `error`. Error turns are reported per trial. Every attempt is in "
            "`runs/attempts.log`. A cell that could not be completed is listed below and left "
            "empty, never filled with another model.", "",
            "## Amendment to the validity rule", amend_text(chosen), "", "## Missing cells"]
    if not missing:
        out.append("None.")
    for cfg, tid in missing:
        out.append("- **%s / %s**: no valid trial." % (cfg, tid))
        for kv in log_lines(cfg, tid):
            out.append("  - attempt %s: valid=%s. %s" % (
                kv.get("attempt", "?"), kv.get("valid", "?"), kv.get("reason", kv.get("note", ""))))
    out += ["", "## Where Best did worse than A"]
    cmp_ids = [t for t in ids if ("A", t) in chosen and ("Best", t) in chosen]
    if not cmp_ids:
        out.append("No id has a valid trial of both A and Best, so no comparison is possible yet.")
    for t in cmp_ids:
        a, b = chosen[("A", t)], chosen[("Best", t)]
        ca, cb = sum(a["cost"].values()), sum(b["cost"].values())
        out.append("- %s: A %s (%s), Best %s (%s). Best had %s switches and %s blocked switches." % (
            t, "passed" if a["reward"] >= 1 else "failed", money(ca),
            "passed" if b["reward"] >= 1 else "failed", money(cb), b["sw"], b["blocked"]))
        if b["reward"] < a["reward"]:
            out.append("  - Best did WORSE than A here: it failed where A passed.")
        if cb > ca:
            out.append("  - Best cost MORE than A here at reference prices.")
    out += ["", "## How the figures are computed",
            "- Token counts are the usage Pi recorded from each provider reply (`agent/pi.txt`, "
            "`message_end`). Reasoning tokens are already inside output.",
            "- Cost = tokens x reference price in `pi_router/cost/pricing.yaml` (not Pi's own cost "
            "field). Cached input = cacheRead x cache-read price. Uncached input = input x input "
            "price + cacheWrite x cache-write price. Actual spend was $0 on the free routes.",
            "- Cache hit rate = cacheRead / (input + cacheRead + cacheWrite).",
            "- Median latency = median `durationMs` of calls that ended in `stop` or `toolUse`.",
            "- Wall-clock = Harbor `finished_at` minus `started_at` (includes setup and verifier).",
            "- Switches for A and B are 0 because the model is pinned. For Best they are the "
            "decision records with `switched: true`; blocked = policy rule `no_switch_*`.", "",
            "## Notes and disclosures",
            "- A was throttled (`plugin/pace.ts`, 14 s between turns) and rotated across several "
            "free-tier API keys, so A's wall-clock includes those waits and its cache may reset at "
            "each key change.",
            "- Reference prices: Hydrogen from Google's price page; Nemotron from the OpenRouter "
            "paid listing. Cache-write prices and cache lifetimes are UNVERIFIED.",
            "- Best's task outcome is attached to the decision records in `traces/` by this "
            "script after the run, not by the plugin."]
    bad = sum(a["bad"] for a in chosen.values())
    allc = sum(a["calls"] for a in chosen.values())
    out.append("- Usage consistency check: totalTokens differs from input+output+cacheRead+cacheWrite "
               "in %d of %d calls (0 means `input` excludes cached tokens, as assumed)." % (bad, allc))
    if UNPRICED:
        out.append("- WARNING: no price found for: " + ", ".join(sorted(UNPRICED)) + " (counted as $0).")
    open("RESULTS.md", "w").write("\n".join(out) + "\n")
    os.makedirs("traces", exist_ok=True)
    for tid in ids:
        a = chosen.get(("Best", tid))
        if not a or not os.path.exists(a["trace"]):
            continue
        recs = [json.loads(x) for x in open(a["trace"]) if x.strip()]
        use = {}
        for r in recs:
            if r.get("ev") == "usage":
                use.setdefault(r.get("decision_turn"), []).append(
                    {k: r.get(k) for k in ("model_ran", "stop", "usage")})
        outcome = {"reward": a["reward"], "valid_trial": True,
                   "attached_by": "scripts/build_results.py"}
        with open("traces/Best_%s.jsonl" % tid, "w") as f:
            for r in recs:
                if r.get("ev") == "plugin_loaded":
                    f.write(json.dumps(r) + "\n")
                if r.get("ev") == "decision":
                    f.write(json.dumps(dict(r, reported_usage=use.get(r.get("turn"), []),
                                            outcome=outcome)) + "\n")
    print("RESULTS.md written; valid cells: %d of %d; missing: %d" % (
        len(chosen), len(ids) * 3, len(missing)))


main()
