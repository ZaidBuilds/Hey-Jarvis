# Phase Spec Template

## Phase ID
Phase 03 - Voice Core Separation

## Objective
Reduce direct frontend coupling by separating voice wake/listen orchestration and
UI bridge calls from the command execution core.

## In Scope
- Introduce a UI bridge for frontend callback operations.
- Introduce a voice orchestrator for wake word and offline listen flows.
- Add a structured command execution result for API and runtime callers.
- Route service and wake-word command execution through the structured path.

## Out of Scope
- Full realtime voice migration.
- Replacing Eel.
- Rebuilding the plugin system.
- Frontend redesign.

## Deliverables
- `jarvis/runtime/ui_bridge.py`
- `jarvis/runtime/voice_orchestrator.py`
- Structured command execution path in the command router
- Service/API use of the structured execution path

## Data/API Changes
- Local API responses may now include structured execution metadata.
- No database schema changes.

## Risks and Mitigations
- Risk: command behavior changes while refactoring.
  Mitigation: preserve `allCommands()` as the compatibility entrypoint.
- Risk: circular imports in runtime modules.
  Mitigation: keep imports lazy in orchestrator paths.

## Validation Plan
- Run the comprehensive feature test.
- Run service verification.
- Run normalized verification through the launcher.

## Exit Criteria
- Wake-word and hotkey offline flows share one orchestrator.
- UI updates use a bridge rather than raw frontend calls in core voice paths.
- Structured command results exist for non-UI callers.
