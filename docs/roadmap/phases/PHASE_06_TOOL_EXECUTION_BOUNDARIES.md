# Phase 06 Tool Execution Boundaries

## Phase ID
Phase 06 - Tool Execution Boundaries

## Objective
Turn the existing tool metadata into real execution boundaries so risky desktop
actions are contract-defined, policy-checked, and executed through a dedicated
tool path instead of inline command-router branches.

## In Scope
- Add explicit built-in tool contracts with permissions and risk levels.
- Add a policy layer that can allow or deny tool/plugin execution by source.
- Move built-in action execution into a dedicated executor module.
- Apply the same policy path to plugins and fix class-level plugin permission inheritance.
- Expose richer tool contract metadata through the runtime catalog.

## Out of Scope
- Per-user permission editor in the dashboard.
- Persistent approval workflow for destructive actions.
- Full remote client architecture or internet-facing deployment.

## Deliverables
- `jarvis/core/tool_contracts.py`
- `jarvis/core/tool_policy.py`
- `jarvis/core/tool_executor.py`
- command router updated to use structured tool execution results
- plugin registry updated to enforce plugin permissions and return structured results
- richer tool catalog payload with built-in contracts

## Data/API Changes
- `get_tool_catalog()` now includes `builtin_contracts`.
- `list_plugins()` now exposes `risk_level` and `allowed_sources`.
- `process_command()` now preserves the requested action on denied tool calls and returns an error reason for blocked execution.

## Risks and Mitigations
- Risk: policy is bypassed by direct action calls in the router.
  Mitigation: move action execution into `tool_executor.py` and make the router call that path only.
- Risk: plugin permissions remain ineffective because they were declared at class level.
  Mitigation: base plugin constructor now inherits class defaults when instance args are omitted.
- Risk: API clients can still trigger high-risk desktop actions.
  Mitigation: deny risky API actions by default unless `JARVIS_ALLOW_REMOTE_CONTROL=1`.

## Validation Plan
- run comprehensive feature tests
- run service verification
- smoke-test an API-sourced risky action denial and a safe API action

## Exit Criteria
- built-in actions have explicit contracts
- risky API actions are denied before execution
- plugins use the same permission policy path
- tool execution is separated from chat routing
