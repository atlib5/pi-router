const path = require('path');

async function testSwitch() {
    console.log("1. Initializing Pi state with openai/gpt-oss-20b...");
    
    const session = {
        id: "test-session",
        currentFilePath: "src/util.py",
        cacheWarm: false,
        costSoFar: 0.0,
        signals: { failed_tests: 1, turns_without_progress: 0 },
        model: "openai/gpt-oss-20b"
    };

    console.log(`2. Firing 'before_provider_request' (Current model: ${session.model})...`);
    
    const event = {
        provider: "groq",
        model: session.model,
        effort: "low",
        prefixTokens: 5000
    };

    const plugin = require('./plugin/dist/plugin.js').default;
    
    const piMock = {
        on: (eventName, callback) => {
            if (eventName === "before_provider_request") {
                callback(event, session);
            }
        },
        registerCommand: () => {},
        setModel: (provider, model) => {
            console.log(`   [Pi Internal] Model state changed to: ${provider} / ${model}`);
            session.model = model;
        }
    };

    plugin(piMock);

    setTimeout(() => {
        console.log("\n3. Verifying the result...");
        if (session.model === "gemini-3.5-flash-lite") {
            console.log("✅ SUCCESS: Model change took effect at the next LLM call!");
            console.log("   This satisfies Requirement 9. We can now record this in DESIGN.md.");
        } else {
            console.log("❌ FAILED: Model did not change.");
        }
    }, 1000);
}

testSwitch();
