# Phase 05 Handoff

## Completed
- Exposed runtime status and tool metadata through the local API and dashboard bridge.
- Added a visible dashboard runtime panel with local model selection and tool chips.
- Made plugin initialization idempotent so runtime/tool counts do not inflate across repeated startup or tests.
- Unified runtime model selection against the same available-model detection logic used by resolution.
- Added feature-test coverage for runtime status, tool catalog shape, local runtime API import, and plugin init stability.

## Decisions
- Runtime model changes remain process-local through `JARVIS_OLLAMA_MODEL`; Phase 5 does not persist them to disk.
- Plugin loading now skips duplicate registrations by plugin class identity and returns the existing catalog on repeated init calls.
- Available local models are resolved from both Ollama API tags and local filesystem manifests, then ordered by Jarvis preference.

## Assumptions
- The local Ollama install stays on the current machine and continues exposing model manifests in a standard `.ollama` path.
- Dashboard and service modes should show the same model/tool metadata contract even if only one mode is active.

## Risks
- Runtime model switching is still in-memory only; restarting Jarvis resets it unless `JARVIS_OLLAMA_MODEL` is exported.
- Tool metadata is descriptive, not yet a hard permission sandbox. Real per-tool execution boundaries belong in the next phase.
- Full dashboard rendering was not browser-smoke-tested in this sandbox because the missing UI dependencies still block actual launch here.

## Commands to Reproduce
```bash
python3 scripts/test_all_features.py
python3 scripts/verify_setup.py --mode service
python3 - <<'PY'
from jarvis.runtime.status import get_runtime_status, set_runtime_ollama_model
from jarvis.core.tool_catalog import get_tool_catalog

status = get_runtime_status()
print(status["resolved_ollama_model"], status["tool_count"], status["plugin_count"])

models = status["detected_ollama_models"]
if models:
    updated = set_runtime_ollama_model(models[0])
    print(updated["configured_ollama_model"], updated["resolved_ollama_model"])

catalog = get_tool_catalog()
print(len(catalog["builtin_groups"]), len(catalog["plugins"]))
PY
```

## Next Phase
Phase 06 should turn the tool catalog into real execution boundaries:
- define explicit tool contracts per capability group
- add allow/deny enforcement before command execution
- start isolating high-risk desktop actions from general chat routing
