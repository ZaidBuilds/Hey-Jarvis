# Masterplan Stage 02 Proactive Assistant

## Phase ID
Masterplan Stage 02 - Proactive Assistant

## Objective
Make Jarvis act less like a passive command runner and more like a context-aware
assistant by generating daily digests, next-step guidance, workflow routines,
and follow-up prompts using organizer state.

## In Scope
- Add a proactive runtime engine that analyzes planner state into priorities and suggestions.
- Add digest, next-step, focus-mode, and routine guidance commands.
- Upgrade workflow routines to return organizer-aware startup and closeout plans.
- Expose proactive state to the dashboard runtime panel and service/client API.
- Route post-command follow-up prompts through the proactive engine with cooldown protection.

## Out of Scope
- Habit-learning from long-term telemetry beyond lightweight heuristics.
- External calendar, email, or messaging providers.
- Autonomous task execution without user-triggered commands.
- Background job queues or multi-user notification systems.

## Deliverables
- `jarvis/runtime/proactivity.py`
- `ProactiveAssistantPlugin`
- organizer-aware `daily_briefing()` and workflow plans
- proactive snapshot surfaces in dashboard, API, and CLI
- Stage 02 tests, docs, and roadmap update

## Data/API Changes
- new `GET /proactive`
- new Eel surface: `get_proactive_snapshot_ui()`
- new client command: `python scripts/jarvis_client.py proactive`

## Risks and Mitigations
- Risk: proactive prompts become noisy after every command.
  Mitigation: only emit follow-up prompts for high-priority items and apply cooldown throttling.
- Risk: workflow routines become side-effect heavy.
  Mitigation: return explicit routine plans and keep launched apps limited to narrow known cases.
- Risk: service mode regresses when optional system packages are missing.
  Mitigation: keep proactive logic planner-based and make briefing system metrics resilient to missing `psutil`.

## Validation Plan
- compile changed Python modules
- run comprehensive feature tests
- run service verification
- smoke-test proactive plugin flows and proactive snapshot output

## Exit Criteria
- Jarvis can generate a daily digest and suggest the next best action
- proactive suggestions are visible in runtime surfaces
- workflow plans reflect current organizer state
- Stage 2 has spec, tests, handoff, and roadmap continuity
