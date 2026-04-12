# Reference Repos

This directory tracks the external repos used for architecture study and
selective pattern reuse. They are references, not production runtime code.

## Included References

### `livekit-agents`
- Source: `https://github.com/livekit/agents`
- Best fit for Jarvis:
  realtime voice sessions, interruption handling, turn detection, structured
  tool calls, and cleaner voice/runtime separation
- Why it matters:
  Jarvis still mixes browser mic behavior with command routing; LiveKit-style
  session boundaries would make the voice stack more reliable

### `ovos-core`
- Source: `https://github.com/OpenVoiceOS/ovos-core`
- Best fit for Jarvis:
  offline-first assistant pipelines, skill boundaries, persona routing, wake
  word lifecycle, and message-driven assistant flow
- Why it matters:
  Jarvis already has plugins and voice modules, but the lifecycle between them
  is still tighter than it should be

### `jarvis-voice-assistant`
- Source: `https://github.com/mikecavallo/jarvis-voice-assistant`
- Best fit for Jarvis:
  smaller Python assistant structure, local state separation, config sanity,
  and lightweight modularity patterns
- Why it matters:
  Jarvis has grown quickly; this reference is useful for simplifying state,
  config, and memory boundaries without overengineering

### `openinterpreter-01`
- Source: `https://github.com/openinterpreter/01`
- Best fit for Jarvis:
  server/client split, remote companion model, approval-aware computer control,
  and voice interface patterns for execution-heavy tasks
- Why it matters:
  Jarvis already has a local API and operator runtime, so this reference helps
  harden the companion-client and approval model

## Working Tree Note

In git history, the repo pointers for these references are recorded as external
submodule entries. If the actual folders are missing in the current checkout,
use `EXTRACTION_MAP.md` and `docs/architecture/JARVIS_INTEGRATION_MAP.md` as
the authoritative record of what should be extracted from them conceptually.
