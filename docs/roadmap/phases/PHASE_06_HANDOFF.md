# Phase 06 Handoff

## Completed
- Added explicit built-in tool contracts with permissions, risk levels, and confirmation flags.
- Added a central policy evaluator that blocks risky API actions unless `JARVIS_ALLOW_REMOTE_CONTROL=1`.
- Moved built-in tool execution out of `command.py` into a dedicated executor module.
- Switched the command router to structured tool execution results so blocked actions stay visible as denied instead of falling through.
- Fixed plugin permission inheritance and enforced plugin access through the same policy layer.
- Extended the tool catalog payload with built-in contract metadata and richer plugin metadata.

## Decisions
- API clients are treated as the risky boundary. Desktop mutation actions are denied there by default, but local UI/wake-word paths remain allowed.
- Tool denial is treated as a handled command with `success=False`, preserving the action name and denial reason for API consumers.
- Plugin permissions can now be declared at the class level or instance level, with class defaults applied automatically.

## Assumptions
- Local voice, UI, and hotkey sources are considered trusted enough to retain current desktop-control behavior.
- `JARVIS_ALLOW_REMOTE_CONTROL` is the single coarse-grained override for API-driven desktop mutations in this phase.
- Existing startup/service wiring should continue to initialize plugins before normal runtime use, even though the catalog can now self-initialize safely.

## Risks
- The remote-control override is coarse-grained. A future phase should split it into narrower policies by capability group.
- Destructive power actions still stop at verbal confirmation only; there is no durable approval queue yet.
- Some older helper functions remain in `command.py` as legacy sub-routers and are now secondary to the executor path.

## Commands to Reproduce
```bash
python3 scripts/test_all_features.py
python3 scripts/verify_setup.py --mode service
python3 - <<'PY'
from jarvis.core.command import process_command

blocked = process_command("take screenshot", source="api", emit_ui=False)
print(blocked.handled, blocked.success, blocked.action, blocked.error)

safe = process_command("what time is it", source="api", emit_ui=False)
print(safe.handled, safe.success, safe.action, safe.error)
PY
```

## Next Phase
Phase 07 should build on this boundary layer instead of bypassing it:
- authenticated multi-device/local clients on top of the existing API
- source-specific policies instead of a single remote-control override
- packaging and deployment documentation for running Jarvis as a stable service
