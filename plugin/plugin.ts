import { execSync } from "child_process";
import * as path from "path";

export default function (pi: any) {
  // __dirname is /plugin/dist, so we go up two levels to get the project root
  const repoRoot = path.resolve(__dirname, "..", "..");

  pi.on("before_provider_request", async (event: any, session?: any) => {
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
        env: { ...process.env, PYTHONPATH: repoRoot } // Ensure Python can find the module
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
    description: "Show recent routing decisions",
    handler: async (args: string) => {
      try {
        const output = execSync(`python3 -m pi_router.commands.route traces/pi_session.jsonl`, {
          cwd: repoRoot
        }).toString();
        console.log(output);
      } catch (err) {
        console.log("No routing decisions found yet.");
      }
    }
  });
}
