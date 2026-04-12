/**
 * JARVIS Dashboard - Core Logic (Elite Edition)
 * Updated for the new 3-column Agent Playground layout.
 */
(function() {
    const rawEel = window.eel && typeof window.eel.expose === "function" ? window.eel : null;
    const isDev = !rawEel;

    // --- State Management ---
    const State = {
        isProcessing: false,
        isListening: false,
        session: { id: null, turn: null },
    };

    // --- DOM Cache ---
    const UI = {
        transcript: document.getElementById("VenomTranscript"),
        input: document.getElementById("chatbox"),
        statusPill: document.getElementById("audio-state-pill"),
        clock: document.getElementById("status-clock"),
        visualizer: document.getElementById("VoiceVisualizer")
    };

    const $ = (id) => document.getElementById(id);
    const setText = (id, val) => { const el = $(id); if (el) el.textContent = val || "--"; };

    // --- UI State Orchestration ---

    /**
     * Updates the UI state based on the current activity phase.
     * Phases: 'idle', 'active' (speaking/thinking), 'listening'
     */
    function setStage(phase, status) {
        if (UI.statusPill) UI.statusPill.textContent = status;

        // Manage Voice Visualizer Animation
        if (UI.visualizer) {
            const isActive = phase === 'active' || phase === 'listening' || status === 'Speaking' || status === 'Listening' || status === 'Thinking' || status === 'Ready';
            if (isActive) {
                UI.visualizer.classList.add("active");
            } else {
                UI.visualizer.classList.remove("active");
            }
        }
    }

    function appendMessage(role, text) {
        if (!UI.transcript || !text) return;

        // If this is a final message from a streaming source, remove the streaming line first
        const streamingLine = UI.transcript.querySelector(`.activity-line.${role}.streaming`);
        if (streamingLine) {
            streamingLine.remove();
        }

        const line = document.createElement("div");
        line.className = `activity-line ${role}`;
        line.innerHTML = `
            <div class="message-body">${text}</div>
        `;

        UI.transcript.appendChild(line);
        while (UI.transcript.children.length > 50) UI.transcript.removeChild(UI.transcript.firstChild);
        UI.transcript.scrollTop = UI.transcript.scrollHeight;
    }

    function receiveUserText(text, isStreaming = false) {
        if (!text) return;

        let line = UI.transcript.querySelector(".activity-line.user.streaming");
        if (!line) {
            line = document.createElement("div");
            line.className = "activity-line user streaming";
            line.innerHTML = `<div class="message-body"></div>`;
            UI.transcript.appendChild(line);
        }

        const body = line.querySelector(".message-body");
        body.textContent = text;

        if (!isStreaming) {
            line.classList.remove("streaming");
            // Optionally convert to a regular message
            // appendMessage("user", text);
        }

        UI.transcript.scrollTop = UI.transcript.scrollHeight;
    }

    function receiveResponse(text, isStreaming = false) {
        let line = UI.transcript.querySelector(".activity-line.assistant.streaming");
        if (!line) {
            line = document.createElement("div");
            line.className = "activity-line assistant streaming";
            line.innerHTML = `<div class="message-body"></div>`;
            UI.transcript.appendChild(line);
        }

        const body = line.querySelector(".message-body");
        body.textContent = text;

        if (!isStreaming) {
            line.classList.remove("streaming");
            setStage("idle", "Online");
        } else {
            setStage("active", "Speaking");
        }

        UI.transcript.scrollTop = UI.transcript.scrollHeight;
    }

    // --- Handlers ---

    async function handleCommand(text) {
        if (!text.trim()) return;
        appendMessage("user", text);
        if (UI.input) UI.input.value = "";
        
        setStage("active", "Thinking");
        
        if (isDev) {
            setTimeout(() => receiveResponse("Dev preview active. Python backend is not connected."), 1000);
            return;
        }
        rawEel.allCommands(text);
    }

    function updateClock() {
        const now = new Date();
        if (UI.clock) UI.clock.textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hour12: false });
    }

    // --- Initialization ---

    function init() {
        updateClock();
        setInterval(updateClock, 1000);

        if (UI.input) {
            UI.input.addEventListener("keydown", (e) => {
                if (e.key === "Enter") handleCommand(UI.input.value);
            });
        }

        if (rawEel) {
            // -- Identity & Auth --
            rawEel.expose(() => console.log("Face Auth Hidden"), "hideFaceAuth");
            rawEel.expose(() => console.log("Face Auth Success"), "hideFaceAuthSuccess");
            rawEel.expose(() => setStage("idle", "Online"), "hideLoader");
            rawEel.expose(() => setStage("idle", "Online"), "hideStart");
            
            // -- Messaging & STT --
            rawEel.expose(receiveResponse, "receiverText");
            rawEel.expose(receiveUserText, "senderText");
            rawEel.expose((msg) => { 
                console.log("DisplayMessage:", msg);
                // If this is a generic status update, we can show it in log or status pill
            }, "DisplayMessage");

            // -- States & Sounds --
            rawEel.expose(() => {
                setStage("active", "Listening");
            }, "triggerMicClick");
            rawEel.expose(() => setStage("idle", "Online"), "ShowHood");
            rawEel.expose(() => setStage("idle", "Online"), "responseComplete");
            rawEel.expose((enabled) => console.log("Continuous Mode:", enabled), "toggleContinuousMode");
            rawEel.expose(() => {
                const audio = new Audio("static/sounds/assistant_on.mp3");
                audio.play().catch(() => {});
            }, "playAssistantSound");
            
            // Health & Metadata Refresh (Optional)
            setInterval(async () => {
                try {
                    const stats = await window.window.eel.get_system_stats()();
                    if (stats) {
                        // Update any stats in UI if needed
                    }
                } catch(e) {}
            }, 5000);

            rawEel.init();
        } else {
            setStage("idle", "Preview");
            appendMessage("assistant", "Breaking News: You've awoke late at night today. What you up to?");
            appendMessage("assistant", "Hi greetings. Oh, I need to understand what's happening around the world. Can you tell me about that?");
        }
    }

    document.addEventListener("DOMContentLoaded", init);
})();
