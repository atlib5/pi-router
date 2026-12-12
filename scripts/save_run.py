import glob, json, os, shutil, sys
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
label, job = sys.argv[1], sys.argv[2]
note = sys.argv[3] if len(sys.argv) > 3 else ""
src = "jobs/" + job
trials = [d for d in glob.glob(src + "/*__*") if os.path.isdir(d)]
assert len(trials) == 1, trials
tid = os.path.basename(trials[0]).rsplit("__", 1)[0]
n = len(glob.glob("runs/%s/%s/attempt*" % (label, tid))) + 1
dest = "runs/%s/%s/attempt%d" % (label, tid, n)
shutil.copytree(src, dest)
keys = set()
for f in glob.glob(os.path.expanduser("~/.keys/*.txt")):
    keys |= {l.strip() for l in open(f) if len(l.strip()) >= 20}
scrubbed = leaks = 0
for root, _, files in os.walk(dest):
    for f in files:
        p = os.path.join(root, f)
        try:
            s = open(p, encoding="utf-8").read()
        except Exception:
            continue
        t = s
        for k in keys:
            t = t.replace(k, "REDACTED")
        if t != s:
            open(p, "w", encoding="utf-8").write(t)
            scrubbed += 1
        if any(k in t for k in keys):
            leaks += 1
tdir = glob.glob(dest + "/*__*")[0]
r = json.load(open(tdir + "/result.json"))
stops = []
for line in open(tdir + "/agent/pi.txt", errors="replace"):
    try:
        e = json.loads(line)
    except Exception:
        continue
    m = e.get("message") or {}
    if e.get("type") == "message_end" and m.get("role") == "assistant":
        stops.append(m.get("stopReason"))
errs = stops.count("error")
last = stops[-1] if stops else None
rew = ((r.get("verifier_result") or {}).get("rewards") or {}).get("reward")
valid = r.get("exception_info") is None and bool(stops) and last != "error" and rew is not None
line = "label=%s id=%s attempt=%d error_turns=%d exception=%s valid=%s reward=%s job=%s note=%s\n" % (label, tid, n, errs, "none" if r.get("exception_info") is None else "yes", "yes" if valid else "no", rew, job, note or "saved by scripts/save_run.py")
open("runs/attempts.log", "a").write(line)
print("saved to", dest, "| scrubbed:", scrubbed, "| files still holding a key:", leaks)
print(line.strip())
