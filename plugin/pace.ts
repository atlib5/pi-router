import * as fs from "fs";
const GAP_MS = 14000;
const PER_KEY = 18;
const keys = (process.env.GEMINI_KEYS ?? "").split(",").map((s) => s.trim()).filter(Boolean);
let idx = 0, used = 0, last = 0;
function plog(o: any) {
  try { fs.appendFileSync("/logs/agent/pace.log", JSON.stringify({ t: Date.now(), ...o }) + "\n"); } catch {}
}
function setKey(pi: any) {
  fs.writeFileSync("/tmp/gkey", keys[idx], { mode: 0o600 });
  pi.registerProvider("google", { apiKey: "!cat /tmp/gkey" });
  plog({ ev: "key_set", key_index: idx, of: keys.length });
}
export default function (pi: any) {
  if (keys.length) { try { setKey(pi); } catch (e: any) { plog({ ev: "key_set_failed", err: String(e?.message ?? e) }); } }
  pi.on("turn_start", async () => {
    const wait = last + GAP_MS - Date.now();
    if (wait > 0) await new Promise((r) => setTimeout(r, wait));
    last = Date.now();
    plog({ ev: "turn", waited_ms: Math.max(wait, 0), key_index: idx });
  });
  pi.on("message_end", async (e: any) => {
    if (e?.message?.role !== "assistant") return;
    used++;
    plog({ ev: "request", key_index: idx, used, stop: e.message.stopReason });
    if (keys.length && used >= PER_KEY && idx < keys.length - 1) {
      idx++; used = 0;
      try { setKey(pi); } catch (err: any) { plog({ ev: "key_set_failed", err: String(err?.message ?? err) }); }
    }
  });
}
