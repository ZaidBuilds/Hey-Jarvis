# Masterplan Stage 04 Tool and Integration Platform

## Phase ID
Masterplan Stage 04 - Tool and Integration Platform

## Objective
Evolve Jarvis from a command-and-client runtime into a reusable platform by
adding provider adapters, a longer-form workflow engine, a durable event bus,
and platform inspection/execution surfaces across API, CLI, and dashboard.

## In Scope
- Add a durable event bus for workflow and automation events.
- Add provider adapter registry for calendar, browser, coding workspace, and Home Assistant readiness.
- Add a workflow engine with reusable templates, execution history, and dry-run support.
- Trigger workflow suggestion events from planner activity through built-in event rules.
- Expose platform state and workflow execution through local API, client CLI, runtime status, and dashboard.

## Out of Scope
- Full external provider OAuth/authentication flows.
- Real Home Assistant control, browser-driving sessions, or calendar writeback sync.
- Marketplace/distribution system for third-party plugins.
- Stage 05 reliability work such as approval queues, replayable traces, or health guards.

## Deliverables
- `jarvis/runtime/events.py`
- `jarvis/runtime/integrations.py`
- `jarvis/runtime/workflows.py`
- `jarvis/runtime/platform.py`
- durable `automation_events` and `workflow_runs` tables
- planner/client event emission hooks
- `/platform` API surfaces and `jarvis_client.py` platform commands
- dashboard runtime platform section
- Stage 04 tests, docs, and roadmap update

## Data/API Changes
- new tables:
  - `automation_events`
  - `workflow_runs`
- new API routes:
  - `GET /platform`
  - `GET /platform/integrations`
  - `GET /platform/workflows`
  - `GET /platform/events`
  - `POST /platform/workflows/run`
- new Eel surface:
  - `get_platform_snapshot_ui(...)`
- new CLI commands:
  - `python scripts/jarvis_client.py platform`
  - `python scripts/jarvis_client.py integrations`
  - `python scripts/jarvis_client.py workflows`
  - `python scripts/jarvis_client.py events`
  - `python scripts/jarvis_client.py run-workflow ...`

## Risks and Mitigations
- Risk: Stage 4 becomes a fake integration layer with no visible value.
  Mitigation: wire adapters into executable workflow steps, event rules, API, CLI, and dashboard surfaces.
- Risk: platform workflows introduce unsafe side effects too early.
  Mitigation: keep workflow execution dry-run by default and make Stage 4 integrations mostly read-oriented or planning-oriented.
- Risk: event volume becomes noisy.
  Mitigation: keep only lightweight built-in trigger rules and expose recent-event inspection for debugging.

## Validation Plan
- compile changed Python modules
- run comprehensive feature tests
- run service verification
- run a live service/API demo of platform snapshot and workflow execution

## Exit Criteria
- Jarvis exposes named provider adapters with metadata and actions
- workflows execute through a real engine with persistent run history
- planner activity can emit workflow suggestion events
- API, CLI, and dashboard can inspect platform state
- Stage 4 has spec, tests, handoff, and roadmap continuity
