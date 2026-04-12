# External Feature Extraction Map

This file answers one question: which ideas from the external/cloud-inspired
reference repos actually help Jarvis, and where should they land in the real
codebase?

## Already Reflected In Jarvis

These features are already present in the current repo:

### Cloud fallback and model routing
- Current code:
  - `jarvis/ai/features.py`
  - `jarvis/ai/streaming.py`
  - `jarvis/config.py`
- What is already extracted:
  - local Ollama first
  - Google AI Studio fallback
  - streaming response path
  - model resolution and fallback messaging

### Agentic smart tools
- Current code:
  - `jarvis/tools/smart_tools.py`
  - `jarvis/core/tool_executor.py`
  - `jarvis/core/command.py`
- What is already extracted:
  - build projects
  - read files
  - write code
  - run commands
  - search web
  - fetch URLs
  - grep and file search
  - todo flow
  - summarize flow

### Service mode and companion boundary
- Current code:
  - `scripts/runtime/run.py`
  - `jarvis/service/voice_service.py`
  - `jarvis/api/local_api.py`
- What is already extracted:
  - dashboard mode
  - headless service mode
  - authenticated local API
  - client registry
  - runtime status snapshots

### Operator runtime and approval model
- Current code:
  - `jarvis/operator/runtime.py`
  - `jarvis/operator/store.py`
  - `jarvis/operator/manifests.py`
- What is already extracted:
  - persisted tasks
  - approval requests
  - terminal/browser/filesystem routing
  - specialist manifest selection
  - artifacts and audit trail

## High-Value Reference Features Still Missing

These are the features worth extracting next because they improve reliability
instead of only adding surface area.

### From `livekit-agents`
- Extract next:
  - realtime voice session boundary separate from the dashboard
  - explicit turn detection and interruption handling
  - barge-in safe TTS interruption
  - structured tool calls over a session object
  - session-level voice tests
- Why:
  Jarvis still depends heavily on browser mic flow and Eel coupling
- Where it should land:
  - new `jarvis/realtime/` or `services/realtime_agent/`
  - reduced logic inside `jarvis/main.py`
  - thinner `frontend/` voice bridge
- Priority:
  `P1`

### From `ovos-core`
- Extract next:
  - stronger skill lifecycle boundaries
  - assistant pipeline stages for wake word -> STT -> intent -> dialog -> action
  - message-bus style decoupling between voice and action layers
  - better persona and fallback composition
- Why:
  Jarvis has plugins, but runtime flow is still too direct and stateful
- Where it should land:
  - `jarvis/plugins/`
  - `jarvis/voice/`
  - `jarvis/core/personality.py`
  - `jarvis/runtime/`
- Priority:
  `P1`

### From `jarvis-voice-assistant`
- Extract next:
  - cleaner config and state separation
  - smaller local assistant module boundaries
  - less duplication between compatibility shims and active modules
- Why:
  this improves maintainability and makes the code easier to trust
- Where it should land:
  - `jarvis/config.py`
  - `jarvis/core/state.py`
  - `jarvis/core/user_profile.py`
  - `jarvis/database/`
- Priority:
  `P2`

### From `openinterpreter-01`
- Extract next:
  - stronger server/client device separation
  - richer approval UX for execution-heavy actions
  - better remote companion patterns
  - clearer artifact/result packaging for long tasks
- Why:
  Jarvis already has a local API and operator runtime, so this is the most
  natural reference for turning them into a proper companion system
- Where it should land:
  - `jarvis/api/local_api.py`
  - `jarvis/operator/`
  - `scripts/runtime/jarvis_client.py`
- Priority:
  `P2`

## Reliability-First Extraction Order

If the goal is to make Jarvis more reliable and feature-rich without bloating
it, extract in this order:

1. `livekit-agents`
   Focus on session lifecycle, interruptions, and realtime voice reliability.
2. `ovos-core`
   Focus on pipeline boundaries, skills, and offline-first voice flow.
3. `openinterpreter-01`
   Focus on companion clients, approvals, and remote execution boundaries.
4. `jarvis-voice-assistant`
   Focus on simplification and cleanup of state/config structure.

## Concrete Next Builds For Jarvis

These are the actual code changes that would convert the reference ideas into
product improvements:

### Build 1: Voice runtime split
- Create a dedicated realtime voice runtime module
- Move browser mic logic out of the command router
- Add interruption-safe speaking state

### Build 2: Plugin contract hardening
- Define a stricter plugin capability schema
- Separate dialog skills from execution tools
- Route wake-word and offline intent through the same pipeline

### Build 3: Companion runtime hardening
- Expand the local API contract
- Surface operator approvals and artifacts in the dashboard
- Make service mode and dashboard mode report the same runtime truth

### Build 4: Config and state cleanup
- Reduce duplicate legacy facades
- Split transient runtime state from persistent memory/profile state
- Make advanced features easier to configure and test
