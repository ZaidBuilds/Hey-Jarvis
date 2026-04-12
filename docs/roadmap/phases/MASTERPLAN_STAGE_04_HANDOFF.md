# Masterplan Stage 04 Handoff

## Completed
- Added a durable event bus with stored automation events and built-in workflow suggestion rules.
- Added provider adapter metadata and execution paths for calendar, browser, coding workspace, and Home Assistant readiness.
- Added a workflow engine with reusable templates, dry-run execution, persistent run history, and workflow lifecycle events.
- Routed planner creation flows and client lifecycle updates into the event bus.
- Exposed platform state and workflow execution through the local API, supported client CLI, runtime status, and dashboard runtime panel.
- Added Stage 4 tests covering provider/workflow catalog, event-trigger suggestions, and workflow execution.

## Decisions
- Stage 4 integrations are planning/read-focused by default rather than full external-control implementations.
- Workflow execution is dry-run by default for platform surfaces to avoid premature unsafe automation.
- Home Assistant remains a configuration-ready adapter in this stage rather than a live controlled dependency.

## Assumptions
- Local planner data remains the default calendar/event source unless an external calendar provider is configured later.
- Git workspace inspection is sufficient for the coding adapter until a richer repo-aware service exists.
- The current single-user local deployment can tolerate SQLite-backed event and workflow history.

## Risks
- Platform workflows still rely on simple step types and do not yet include approval checkpoints or retries.
- Browser and home integrations are still adapter-level abstractions, not full production connectors.
- Runtime panel density continues to grow, so a dedicated platform view may be needed in a later UI pass.

## Commands to Reproduce
```bash
python3 -m py_compile \
  jarvis/runtime/events.py \
  jarvis/runtime/integrations.py \
  jarvis/runtime/workflows.py \
  jarvis/runtime/platform.py \
  jarvis/api/local_api.py \
  scripts/jarvis_client.py

python3 scripts/test_all_features.py
python3 scripts/verify_setup.py --mode service

python3 -c "from jarvis.runtime.platform import get_platform_snapshot; from jarvis.runtime.workflows import execute_workflow; print(get_platform_snapshot()); print(execute_workflow('meeting prep', source='handoff', dry_run=True))"

python3 scripts/jarvis_client.py platform
python3 scripts/jarvis_client.py run-workflow \"meeting prep\"
```

## Next Stage
Masterplan Stage 05 should harden the platform operationally:
- approval queue for risky actions and workflow steps
- replayable traces and failure/debug history
- health guards around long-running services and workflows
- reliability metrics beyond the current lightweight observability layer
