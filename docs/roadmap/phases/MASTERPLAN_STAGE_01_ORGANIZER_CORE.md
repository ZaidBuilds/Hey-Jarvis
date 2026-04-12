# Masterplan Stage 01 Organizer Core

## Phase ID
Masterplan Stage 01 - Organizer Core

## Objective
Strengthen Jarvis for daily personal workflow use by consolidating tasks, notes,
reminders, agenda items, and contact lookup into one persistent local organizer
surface shared by voice, dashboard, and service mode.

## In Scope
- Add persistent planner storage for tasks, notes, reminders, events, and contacts.
- Upgrade task handling to support due dates and a shared planner backend.
- Add organizer commands for notes, reminders, agenda, and contact lookup.
- Expose planner snapshot surfaces to the dashboard and local API/client.
- Update daily briefing/task surfaces to reflect planner data.

## Out of Scope
- External calendar, email, or messaging provider integrations.
- Contact write/update flows beyond the existing dashboard/database surfaces.
- Multi-user planner sharing or cloud sync.
- Workflow engine, approval queue, or full proactive routines.

## Deliverables
- `jarvis/runtime/planner.py`
- planner-backed `TaskPlugin`
- `OrganizerPlugin` for notes, reminders, agenda, and contact lookup
- planner dashboard panel and quick commands
- `GET /planner` and `jarvis_client.py planner`
- Stage 01 tests, docs, and resumable roadmap

## Data/API Changes
- `tasks` table now supports due date, priority, source, and update metadata
- new planner tables: `planner_notes`, `planner_reminders`, `planner_events`
- `GET /planner`
- new Eel surface: `get_planner_snapshot_ui(...)`

## Risks and Mitigations
- Risk: organizer data ends up fragmented between old helpers and new planner code.
  Mitigation: route task, reminder, and note helpers through the planner backend.
- Risk: reminder scheduling only works during the current process lifetime.
  Mitigation: persist reminders in SQLite and restore polling on startup.
- Risk: dashboard gains more panels without a useful summary view.
  Mitigation: expose one compact organizer panel instead of separate note/reminder widgets.

## Validation Plan
- compile changed Python modules
- run comprehensive feature tests
- run service verification
- smoke-test planner note/reminder/event creation

## Exit Criteria
- organizer data is persistent and shared across runtime surfaces
- Jarvis can save notes, schedule reminders, and show an agenda through plugins
- dashboard and service runtime can inspect planner state
- Stage 1 has its own spec, tests, and handoff
