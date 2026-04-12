# Cloud Source Feature Ledger

This ledger is the practical extraction list for Jarvis. Each reference idea is
tagged with one of three decisions:

- `extract now`: implement directly in Jarvis because it improves runtime quality
- `adapt later`: keep as a future architecture pattern after the first runtime split
- `do not import`: do not merge blindly; use as reference only

## `livekit-agents`
- `extract now`: session lifecycle, interruption handling, explicit turn states, barge-in safe speaking
- `extract now`: session-level events and testable voice/runtime boundaries
- `adapt later`: websocket transport and multi-device realtime room patterns
- `do not import`: framework-specific networking assumptions that would replace Jarvis wholesale

## `ovos-core`
- `extract now`: pipeline boundaries for wake word -> STT -> intent -> dialog -> action -> TTS
- `extract now`: clearer separation between dialog skills and execution tools
- `adapt later`: message-bus style decoupling across more Jarvis subsystems
- `do not import`: full-stack OVOS runtime replacement

## `openinterpreter-01`
- `extract now`: companion/server split patterns, approval UX ideas, artifact-oriented task packaging
- `adapt later`: richer device companions after the local runtime stabilizes
- `do not import`: direct code merge until AGPL/license review is explicitly approved

## `jarvis-voice-assistant`
- `extract now`: config/state cleanup ideas and simpler local assistant module boundaries
- `adapt later`: small ergonomic patterns for persistent profile and lightweight assistant state
- `do not import`: any code copied without a compatibility and licensing review

## Current Repo Mapping
- `extract now` implemented in this milestone: realtime session runtime, interruption-aware TTS, dashboard/API runtime snapshot unification, richer tool/plugin metadata
- `adapt later`: full remote companion apps, deeper skill lifecycle refactor, stronger agentic code loop beyond the new structured build session
- `do not import`: blind source merges from external repos
