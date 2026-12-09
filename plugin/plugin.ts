import { execSync } from "child_process";
import * as path from "path";
import * as fs from "fs";

export default function (pi: any) {
  const repoRoot = path.resolve(__dirname, "..", "..");

  pi.on("before_provider_request", async (event: any, session?: any) => {
    // Check if routing is turned off
    const statePath = path.join(repoRoot, "traces", ".route_state.json");
    let routingEnabled = true;
    if (fs.existsSync(statePath)) {
      const state = JSON.parse(fs.readFileSync(statePath, "utf-8"));
      if (state.enabled === false) routingEnabled = false;
    }

    if (!routingEnabled) {
      return; // Do nothing, let Pi use its pinned model
    }

    const statePayload = {
      task_id: session?.id || "unknown-task",
      task_path: session?.currentFilePath || "",
      current_provider: event.provider || "gemini",
      current_model: event.model || "gemini-2.5-flash",
      current_effort: event.effort || "medium",
      cache_warm: session?.cacheWarm || false,
      prefix_tokens: event.prefixTokens || 1000,
      output_tokens_assumed: 500,
      cost_so_far_usd: session?.costSoFar || 0.0,
      signals: session?.signals || { failed_tests: 0, repeated_region_edits: 0, turns_without_progress: 0 },
      trace_path: "traces/pi_session.jsonl"
    };

    try {
      const output = execSync(`python3 -m pi_router.cli`, {
        cwd: repoRoot,
        input: JSON.stringify(statePayload),
        env: { ...process.env, PYTHONPATH: repoRoot }
      }).toString();

      const decision = JSON.parse(output);
      if (decision.model && decision.model !== event.model) {
        pi.setModel(decision.provider, decision.model);
      }
    } catch (err) {
      console.error("Router plugin failed:", err);
    }
  });

  pi.registerCommand("route", {
    description: "Show recent routing decisions, get a receipt, or turn routing off/on",
    handler: async (args: string) => {
      const cleanArgs = args.trim().toLowerCase();
      
      if (cleanArgs === "off") {
        const statePath = path.join(repoRoot, "traces", ".route_state.json");
        fs.mkdirSync(path.dirname(statePath), { recursive: true });
        fs.writeFileSync(statePath, JSON.stringify({ enabled: false, pinned_model: "gemini-2.5-pro" }));
        console.log("Routing OFF. Pi is now pinned to gemini-2.5-pro.");
      } 
      else if (cleanArgs === "on") {
        const statePath = path.join(repoRoot, "traces", ".route_state.json");
        if (fs.existsSync(statePath)) fs.unlinkSync(statePath);
        console.log("Routing ON. The router will resume deciding per call.");
      }
      else if (cleanArgs === "receipt") {
        try {
          const output = execSync(`python3 -c "from pi_router.commands.route import route_receipt; print(route_receipt('traces/pi_session.jsonl', 'gemini-2.5-pro', {'input_per_mtok': 1.25, 'output_per_mtok': 10.00, 'cache_read_per_mtok': 0.3125}))"`, {
            cwd: repoRoot
          }).toString();
          console.log(output);
        } catch (err) {
          console.log("No traces found for a receipt yet.");
        }
      }
      else {
        // Default: show recent decisions
        try {
          const output = execSync(`python3 -c "from pi_router.commands.route import route_command; print(route_command('traces/pi_session.jsonl', n=5))"`, {
            cwd: repoRoot
          }).toString();
          console.log(output);
        } catch (err) {
          console.log("No routing decisions recorded yet.");
        }
      }
    }
  });
}
