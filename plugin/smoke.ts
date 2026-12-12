import * as fs from "fs";
const OUT = "/logs/agent/router_trace.jsonl";
function log(o: any) {
  try { fs.appendFileSync(OUT, JSON.stringify({ t: Date.now(), ...o }) + "\n"); } catch {}
}
export default function (pi: any) {
  log({ ev: "plugin_loaded" });
  pi.on("session_start", async (_e: any, ctx: any) => log({ ev: "session_start", model: ctx?.model?.id ?? String(ctx?.model) }));
  pi.on("before_provider_request", async (_e: any, ctx: any) => log({ ev: "before_request", model: ctx?.model?.id ?? String(ctx?.model) }));
  pi.on("model_select", async (e: any) => log({ ev: "model_select", e: JSON.stringify(e).slice(0, 300) }));
  pi.on("message_end", async (e: any) => {
    if (e?.message?.role === "assistant") log({ ev: "assistant_end", model: e.message.model, usage: e.message.usage });
  });
}
