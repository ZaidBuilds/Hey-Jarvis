# Phase 08 Client Audit and Observability

## Phase ID
Phase 08 - Client Audit and Observability

## Objective
Make the service runtime observable and auditable by recording who issued each
command, whether it succeeded, whether it required approval, and how the system
is performing over time.

## In Scope
- Extend command analytics into a per-client audit trail.
- Record approval-required and denied actions in the command history.
- Expose observability history and metrics through the local API, dashboard, and client CLI.
- Add approval-hook metadata to command execution results.
- Update runtime docs and verification for observability support.

## Out of Scope
- Full RBAC or multi-user identity management.
- Persistent approval queues or human approval workflows.
- External log shipping, tracing backends, or public dashboards.

## Deliverables
- enriched `activity_log` schema and analytics queries
- structured observability helpers in `jarvis/runtime/observability.py`
- local API observability endpoints and per-client audit context
- dashboard audit panel with history and metrics
- client CLI support for history, metrics, and explicit client IDs
- Phase 08 tests, docs, and handoff

## Data/API Changes
- `activity_log` now stores source, client identity, host, errors, and approval metadata
- `GET /observability/history?limit=<n>`
- `GET /observability/metrics?hours=<n>`
- command responses now include approval and client metadata

## Risks and Mitigations
- Risk: observability endpoints return malformed input errors poorly.
  Mitigation: validate `limit` and `hours` and return `400` on invalid values.
- Risk: approval-required actions appear in logs as generic failures.
  Mitigation: store `approval_required` and `approval_status` separately from success/failure.
- Risk: client audit trail exists in schema but is not populated by real clients.
  Mitigation: add `--client-id` support to the supported CLI and capture request headers in the API.

## Validation Plan
- run comprehensive feature tests
- run service verification
- smoke-test `shutdown` approval-required metadata
- smoke-test observability helpers

## Exit Criteria
- service runtime records per-client command metadata
- approval-required and denied actions are visible in history and metrics
- dashboard and API expose recent history and aggregate metrics
- supported client CLI can query observability endpoints and identify itself
