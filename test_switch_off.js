const fs = require('fs');
const path = require('path');

async function testSwitchOff() {
    // 1. Turn routing OFF
    const stateDir = path.join(__dirname, "traces");
    fs.mkdirSync(stateDir, { recursive: true });
    fs.writeFileSync(path.join(stateDir, ".route_state.json"), JSON.stringify({ enabled: false }));

    console.log("1. Routing is currently OFF.");
    
    // 2. Mock Pi
    const session = { model: "groq-llama-3.1-8b-instant", signals: { failed_tests: 5 } };
    const event = { provider: "groq", model: session.model };
    const plugin = require('./plugin/dist/plugin.js').default;
    
    let modelChanged = false;
    const piMock = {
        on: (eventName, callback) => {
            if (eventName === "before_provider_request") callback(event, session);
        },
        setModel: () => { modelChanged = true; },
        registerCommand: () => {}
    };

    plugin(piMock);

    setTimeout(() => {
        console.log("2. Firing before_provider_request...");
        if (!modelChanged) {
            console.log("✅ SUCCESS: Plugin respected /route off and did NOT switch models.");
        } else {
            console.log("❌ FAILED: Plugin switched models even though routing was off.");
        }
        
        // Cleanup
        fs.unlinkSync(path.join(stateDir, ".route_state.json"));
        console.log("3. Cleaned up state file.");
    }, 500);
}

testSwitchOff();
