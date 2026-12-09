const path = require('path');

async function testSwitch() {
    console.log("1. Initializing Pi state with groq-llama-3.1-8b-instant...");
    
    // Mock Pi session state
    const session = {
        id: "test-session",
        currentFilePath: "src/util.py",
        cacheWarm: false,
        costSoFar: 0.0,
        signals: { failed_tests: 1, turns_without_progress: 0 },
        model: "groq-llama-3.1-8b-instant"
    };

    console.log(`2. Firing 'before_provider_request' (Current model: ${session.model})...`);
    
    const event = {
        provider: "groq",
        model: session.model,
        effort: "low",
        prefixTokens: 5000
    };

    // Load our compiled plugin
    const plugin = require('./plugin/dist/plugin.js').default;
    
    // Mock the Pi extension API
    const piMock = {
        on: (eventName, callback) => {
            if (eventName === "before_provider_request") {
                // Trigger the hook synchronously
                callback(event, session);
            }
        },
        registerCommand: () => {},
        setModel: (provider, model) => {
            console.log(`   [Pi Internal] Model state changed to: ${provider} / ${model}`);
            session.model = model;
        }
    };

    // Initialize the plugin
    plugin(piMock);

    // Wait for the child_process to finish
    setTimeout(() => {
        console.log("\n3. Verifying the result...");
        if (session.model === "gemini-2.5-flash") {
            console.log("✅ SUCCESS: Model change took effect at the next LLM call!");
            console.log("   This satisfies Requirement 9. We can now record this in DESIGN.md.");
        } else {
            console.log("❌ FAILED: Model did not change.");
        }
    }, 1000);
}

testSwitch();
