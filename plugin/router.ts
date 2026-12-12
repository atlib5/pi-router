import * as fs from "fs";

const CFG = JSON.parse(fs.readFileSync("__CONFIG_PATH__", "utf-8"));
const policy = CFG.policy;
const pricing = CFG.pricing;
const TRACE = "/logs/agent/router_trace.jsonl";
const CACHE_TTL_S: number = CFG.cache_ttl_seconds ?? 300;
const FORCE_TURN: number | null = CFG.test_force_switch_turn ?? null;
const TIER_ORDER: Record<string, number> = { cheap: 0, mid: 1, strong: 2 };

function log(o: any) {
  try { fs.appendFileSync(TRACE, JSON.stringify({ t: Date.now(), ...o }) + "\n"); } catch {}
}
const providerOf = (m: string) => (m.startsWith("nvidia/") ? "nvidia" : m.includes("/") ? "openrouter" : "google");
const tierOf = (m: string) =>
  Object.keys(policy.tiers).find((t) => policy.tiers[t].models.includes(m)) ?? "mid";
const tierModel = (t: string) => policy.tiers[t].models[0];
function price(model: string, key: string): number {
  for (const p of Object.values<any>(pricing.providers)) {
    const v = p.models?.[model]?.[key];
    if (v !== undefined) return v;
  }
  return 0;
}

// ---- Engine interface: swappable, never touches policy ----
interface Rec { engine: string; tier: string; effort: string; confidence: number; explanation: string; }
interface Engine { name: string; recommend(s: any): Rec; }
const RuleEngine: Engine = {
  name: "rule_engine_v1",
  recommend(s) {
    let score = 0; const why: string[] = [];
    if (s.failed_tests >= 1) { score += 2; why.push(`failed_tests=${s.failed_tests} (+2)`); }
    if (s.repeated_region_edits >= 2) { score += 1; why.push(`repeated_edits=${s.repeated_region_edits} (+1)`); }
    if (s.turns_without_progress >= 3) { score += 2; why.push(`turns_without_progress=${s.turns_without_progress} (+2)`); }
    const [tier, effort, confidence] = score >= 3 ? ["strong", "high", 0.8] : score >= 1 ? ["mid", "medium", 0.6] : ["cheap", "low", 0.5];
    return { engine: this.name, tier: tier as string, effort: effort as string, confidence: confidence as number, explanation: why.join("; ") || "no signals, default cheap" };
  },
};
const ENGINES: Record<string, Engine> = { rule_engine_v1: RuleEngine };

// ---- Estimator (port of cost/estimator.py) ----
function estimate(prefix: number, outTok: number, curM: string, candM: string, warm: boolean) {
  const stayIn = (warm ? prefix * price(curM, "cache_read_per_mtok") : prefix * price(curM, "input_per_mtok")) / 1e6;
  const stay = stayIn + (outTok * price(curM, "output_per_mtok")) / 1e6;
  const sw = (prefix * price(candM, "cache_write_per_mtok")) / 1e6 + (outTok * price(candM, "output_per_mtok")) / 1e6;
  const cheaper = (prefix * price(candM, "cache_read_per_mtok")) / 1e6 + (outTok * price(candM, "output_per_mtok")) / 1e6;
  const premium = sw - stay;
  const be = premium <= 0 ? 1 : stay - cheaper <= 0 ? 999999 : Math.floor(premium / (stay - cheaper)) + 1;
  return { stay_usd: stay, switch_usd: sw, break_even_calls: be };
}

// ---- Policy (port of policy/engine.py), applied AFTER the engine ----
function decide(rec: Rec, taskPath: string, warm: boolean, prefix: number, costSoFar: number, curTier: string, est: any, okStreak: number, curModel: string, toolHistory: boolean) {
  const blocked = (m: string) => !!policy.no_switch?.block_switch_into_google_after_foreign_tool_calls && toolHistory && providerOf(m) === "google" && providerOf(curModel) !== "google";
  for (const sp of policy.sensitive_paths) {
    if (taskPath.includes(sp)) {
      if (blocked(tierModel("strong"))) return { allowed: false, model: tierModel("strong"), effort: policy.tiers.strong.min_effort, rule: "sensitive_path_floor_blocked_thought_signature", reason: `${sp} needs strong tier but ${curModel} tool history has no Gemini thought_signature` };
      return { allowed: true, model: tierModel("strong"), effort: policy.tiers.strong.min_effort,
        rule: rec.tier !== "strong" ? "sensitive_path_floor" : "sensitive_path_allowed", reason: `${sp} requires strong tier` };
    }
  }
  const model = tierModel(rec.tier);
  if (costSoFar >= policy.cost_ceiling_per_task_usd)
    return { allowed: false, model, effort: rec.effort, rule: "cost_ceiling", reason: `cost_so_far=${costSoFar.toFixed(4)}` };
  if (blocked(model)) return { allowed: false, model, effort: rec.effort, rule: "no_switch_thought_signature", reason: `switch ${curModel} -> ${model} blocked: tool history from another provider lacks thought_signature (HTTP 400 seen in jobs/2026-12-12__18-18-29)` };
  const stepDown = TIER_ORDER[rec.tier] < TIER_ORDER[curTier];
  if (stepDown && okStreak < policy.step_down.after_consecutive_successes)
    return { allowed: false, model, effort: rec.effort, rule: "step_down_wait", reason: `okStreak=${okStreak}` };
  if (stepDown && est && est.switch_usd > est.stay_usd && est.break_even_calls > policy.no_switch.max_break_even_calls)
    return { allowed: false, model, effort: rec.effort, rule: "no_switch_estimate_uneconomic", reason: `break_even=${est.break_even_calls}` };
  if (!policy.allowed_models.includes(model))
    return { allowed: false, model, effort: rec.effort, rule: "model_not_allowed", reason: model };
  return { allowed: true, model, effort: rec.effort, rule: "engine_recommendation_allowed", reason: `tier=${rec.tier}` };
}

export default function (pi: any) {
  log({ ev: "plugin_loaded", policy_version: policy.version, engine: CFG.engine ?? "rule_engine_v1" });
  const engine = ENGINES[CFG.engine ?? "rule_engine_v1"];
  let enabled = true, turn = 0, lastCallTs = 0, costSoFar = 0, okStreak = 0;
  let failed = 0, noProgress = 0, editedThisTurn = false, lastPath = "";
  const editCount: Record<string, number> = {};
  let pending: any = null; let seenToolKeys = false;

  const callInfo: Record<string, { name: string; path: string }> = {};
  let seenCallKeys = false;
  let lastCacheRead = 0;
  let lastGoogleTs = 0;
  pi.on("tool_call", async (e: any) => {
    if (!seenCallKeys) { seenCallKeys = true; log({ ev: "tool_call_keys", keys: Object.keys(e ?? {}), input_keys: Object.keys(e?.input ?? {}) }); }
    const p = e?.input?.path ?? e?.input?.file_path ?? "";
    if (e?.toolCallId) callInfo[e.toolCallId] = { name: e?.toolName ?? "", path: p };
    if (p) lastPath = p;
  });

  pi.on("tool_execution_end", async (e: any) => {
    const info = callInfo[e?.toolCallId] ?? { name: e?.toolName ?? "", path: "" };
    const name = e?.toolName ?? info.name;
    log({ ev: "tool_end", tool: name, isError: !!e?.isError, path: info.path });
    if (name === "bash") {
      if (e?.isError) { failed++; okStreak = 0; } else { failed = 0; okStreak++; }
    }
    if ((name === "edit" || name === "write") && !e?.isError) {
      editedThisTurn = true;
      editCount[info.path] = (editCount[info.path] ?? 0) + 1;
    }
  });

  pi.on("turn_start", async (_e: any, ctx: any) => {
    turn++;
    if (!enabled) return;
    const curModel: string = ctx.model?.id ?? "";
    const curTier = tierOf(curModel);
    const prefix: number = ctx.getContextUsage?.()?.tokens ?? 0;
    const warm = lastCallTs > 0 && (Date.now() - lastCallTs) / 1000 < CACHE_TTL_S;
    const signals = { failed_tests: failed, repeated_region_edits: Math.max(0, ...Object.values(editCount)), turns_without_progress: noProgress };
    const rec = engine.recommend(signals);
    const candModel = tierModel(rec.tier);
    const est = candModel !== curModel ? estimate(prefix, 500, curModel, candModel, warm) : null;
    const d = decide(rec, lastPath, warm, prefix, costSoFar, curTier, est, okStreak, curModel, Object.keys(callInfo).length > 0);
    let target = d.allowed ? d.model : curModel;
    if (FORCE_TURN !== null && turn === FORCE_TURN) target = policy.allowed_models.find((m: string) => providerOf(m) !== providerOf(curModel)) ?? curModel;
    let switched = false;
    if (target !== curModel) {
      const model = ctx.modelRegistry.find(providerOf(target), target.replace(/^openai\//, "openai/"));
      if (model) switched = (await pi.setModel(model)) === true;
    }
    let pacedMs = 0;
    if (providerOf(target) === "google") { const w = lastGoogleTs + 14000 - Date.now(); if (w > 0) { pacedMs = w; await new Promise((r) => setTimeout(r, w)); } lastGoogleTs = Date.now(); }
    pending = { turn, engine_inputs: signals, engine_output: rec, rule: d.rule, reason: d.reason,
      from: curModel, to: target, switched, prefix_tokens: prefix, cache_warm: warm, last_cache_read: lastCacheRead, estimate: est, paced_ms: pacedMs };
    log({ ev: "decision", ...pending, forced: FORCE_TURN === turn });
  });

  pi.on("message_end", async (e: any, ctx: any) => {
    if (e?.message?.role !== "assistant") return;
    lastCallTs = Date.now(); lastCacheRead = e.message.usage?.cacheRead ?? 0;
    const u = e.message.usage ?? {};
    costSoFar += price(e.message.model ?? "", "input_per_mtok") * (u.input ?? 0) / 1e6
      + price(e.message.model ?? "", "cache_read_per_mtok") * (u.cacheRead ?? 0) / 1e6
      + price(e.message.model ?? "", "output_per_mtok") * (u.output ?? 0) / 1e6;
    log({ ev: "usage", turn, model_ran: e.message.model, stop: e.message.stopReason, usage: u, decision_turn: pending?.turn });
  });

  pi.on("turn_end", async () => {
    noProgress = editedThisTurn ? 0 : noProgress + 1; editedThisTurn = false;
  });

  pi.registerCommand("route", {
    description: "route [off|on]: explain latest decisions, or switch routing off/on",
    handler: async (args: string, ctx: any) => {
      const a = (args ?? "").trim().toLowerCase();
      if (a === "off") { enabled = false; const pin = tierModel("strong"); const m = ctx.modelRegistry.find(providerOf(pin), pin); let ok = false; if (m) ok = (await pi.setModel(m)) === true; log({ ev: "route_off", pinned: pin, ok }); console.log(ok ? `Routing OFF. Pinned to ${pin}.` : "Routing OFF. Could not pin; model stays as is."); return; }
      if (a === "on") { enabled = true; console.log("Routing ON."); return; }
      console.log(pending ? `Turn ${pending.turn}: ran ${pending.to}; rule ${pending.rule} (${pending.reason}); engine said ${pending.engine_output.tier}.` : "No decisions yet.");
    },
  });
}
