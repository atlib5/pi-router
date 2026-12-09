"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
Object.defineProperty(exports, "__esModule", { value: true });
exports.default = default_1;
const child_process_1 = require("child_process");
const path = __importStar(require("path"));
function default_1(pi) {
    // __dirname is /plugin/dist, so we go up two levels to get the project root
    const repoRoot = path.resolve(__dirname, "..", "..");
    pi.on("before_provider_request", async (event, session) => {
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
            const output = (0, child_process_1.execSync)(`python3 -m pi_router.cli`, {
                cwd: repoRoot,
                input: JSON.stringify(statePayload),
                env: { ...process.env, PYTHONPATH: repoRoot } // Ensure Python can find the module
            }).toString();
            const decision = JSON.parse(output);
            if (decision.model && decision.model !== event.model) {
                pi.setModel(decision.provider, decision.model);
            }
        }
        catch (err) {
            console.error("Router plugin failed:", err);
        }
    });
    pi.registerCommand("route", {
        description: "Show recent routing decisions",
        handler: async (args) => {
            try {
                const output = (0, child_process_1.execSync)(`python3 -m pi_router.commands.route traces/pi_session.jsonl`, {
                    cwd: repoRoot
                }).toString();
                console.log(output);
            }
            catch (err) {
                console.log("No routing decisions found yet.");
            }
        }
    });
}
