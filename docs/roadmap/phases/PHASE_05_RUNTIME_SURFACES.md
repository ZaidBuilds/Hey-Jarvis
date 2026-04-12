# Phase 05 Runtime Surfaces

## Phase ID
Phase 05 - Runtime Surfaces

## Objective
Expose Jarvis runtime state, local model details, and tool metadata through the
service API and the dashboard so the assistant is inspectable and operable.

## In Scope
- Add runtime status helpers.
- Add tool catalog helpers.
- Expose runtime and tool metadata through the local API.
- Expose runtime status and local model switching through the dashboard bridge.
- Initialize plugins in service mode so headless tool metadata is accurate.

## Out of Scope
- Full dashboard redesign.
- Persistent model preference UI storage.
- Fine-grained per-tool permission editor.

## Deliverables
- `jarvis/runtime/status.py`
- `jarvis/core/tool_catalog.py`
- new local API endpoints for runtime and tools
- dashboard runtime panel and model selector

## Data/API Changes
- new `GET /runtime`
- new `GET /tools`
- new `POST /runtime/model`

## Risks and Mitigations
- Risk: runtime metadata is empty if plugins are not initialized.
  Mitigation: initialize plugins in service mode.
- Risk: runtime model changes may be inconsistent across imports.
  Mitigation: model resolution reads the env override dynamically.

## Validation Plan
- run service verification
- run comprehensive feature tests
- smoke-test runtime helper functions from Python

## Exit Criteria
- runtime metadata is available from Python and the local API
- dashboard has a visible runtime panel
- local model override works at runtime via helper/API
