# Jarvis Integration Map

## Current Baseline

The current project is a Python-first desktop assistant with:
- `jarvis/main.py` as startup orchestration
- `jarvis/core/command.py` as the command router
- `jarvis/stt`, `jarvis/tts`, `jarvis/wakeword` as audio stack modules
- `jarvis/plugins` as the extension surface
- `frontend/` as an Eel-driven dashboard

This is workable for a local prototype, but it is still tightly coupled:
- UI, voice orchestration, and tool execution are bound together
- browser speech and backend routing are mixed
- headless and UI paths are not separate products yet
- observability and contract testing are thin

## External Repo Mapping

### `research/reference-repos/livekit-agents`
Use for:
- realtime voice session orchestration
- interruption handling and turn detection
- structured tool calling over a network session
- testable voice-agent flows

Map to this repo:
- future replacement for parts of `jarvis/main.py`
- future replacement for browser mic dependence in `frontend/main.js`
- future home for a new `services/realtime_agent/` or `jarvis/realtime/`

Integration approach:
- keep existing command router as the initial tool layer
- expose `allCommands` and selected system actions as structured tools
- move audio transport to a separate realtime service instead of direct Eel

### `research/reference-repos/ovos-core`
Use for:
- offline-first assistant pipeline design
- skill and persona concepts
- better separation between intent handling and assistant personality

Map to this repo:
- informs a redesign of `jarvis/plugins/`
- informs wake-word and offline speech lifecycle in `jarvis/wakeword/` and `jarvis/stt/`
- informs fallback and persona layers around `jarvis/core/personality.py`

Integration approach:
- do not embed OVOS whole
- borrow pipeline and skill-boundary ideas
- keep the current plugin registry but evolve it toward capability-scoped skills

### `research/reference-repos/jarvis-voice-assistant`
Use for:
- smaller-scale modular Python assistant layout
- local state and config separation
- MCP/server ideas that fit a single-machine assistant

Map to this repo:
- informs cleanup of `jarvis/config.py`
- informs future split of `jarvis/core/state.py`, memory, and user profile
- useful as a sanity check against overengineering

Integration approach:
- extract small patterns only
- no direct merge until licensing is clarified

### `research/reference-repos/openinterpreter-01`
Use for:
- device/server split
- remote client model
- voice interface for computer-control workflows

Map to this repo:
- informs a future phone or desktop companion client
- informs how to move from single-process Jarvis to a command server plus clients

Integration approach:
- architecture reference only for now
- AGPL means no blind code import into this repo

## Recommended Target Architecture

### Core Services
- `assistant-api`: authenticated HTTP/WebSocket entrypoint
- `voice-runtime`: wake word, STT, VAD, TTS, realtime sessions
- `tool-runtime`: system control, browser automation, code execution, notes, tasks
- `memory-service`: profile, conversation history, summaries, embeddings later
- `dashboard-client`: frontend app decoupled from Python internals

### Transitional Path
- keep the current router as the first tool gateway
- keep plugins, but define strict tool schemas
- move Eel-specific frontend calls behind adapter functions
- add a clean headless runtime as first-class, not as a side path

## Phase Plan

### Phase 1
- repo intake
- external reference cloning
- integration map

Exit gate:
- reference repos cloned
- roadmap written
- current tests still pass

### Phase 2
- bootstrap hardening
- dependency cleanup
- startup contracts
- config normalization

Exit gate:
- one-command local startup
- reproducible install
- smoke test for dashboard and headless mode

### Phase 3
- voice runtime separation
- offline and realtime pipeline split
- typed tool contracts

Exit gate:
- voice loop works without direct frontend coupling
- interrupt/retry/timeouts are explicit

### Phase 4
- advanced tool bus
- browser automation
- code assistant and secure execution boundaries

Exit gate:
- tool calls are permissioned, logged, and testable

### Phase 5
- dashboard rebuild
- observability
- session history and command analytics

Exit gate:
- dashboard no longer depends on raw Eel bridge calls for every feature

### Phase 6
- multi-device support
- deployment packaging
- scaling and remote control

Exit gate:
- service mode and client mode are both stable
