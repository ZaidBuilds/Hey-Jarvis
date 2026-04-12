# Phase 07 Handoff

## Completed
- Added shared API boundary helpers for loopback detection, auth requirement, source classification, and configuration validation.
- Made the local API configurable via host/port env vars and added a safe startup check that rejects remote binds without a token.
- Split API request sources into `api_local` and `api_remote`.
- Added auth status and boundary metadata to the local API and protected read endpoints when auth is required.
- Added a supported authenticated client CLI in `scripts/jarvis_client.py`.
- Extended runtime status, verification, and run docs with API boundary and deployment details.

## Decisions
- Loopback clients are treated as `api_local`; network clients are treated as `api_remote`.
- `api_remote` remains the restricted source in policy. Loopback clients can use local desktop actions because they already share the same machine boundary.
- Remote binds now require `JARVIS_LOCAL_API_TOKEN` before startup instead of just documenting that risk.

## Assumptions
- Loopback access is acceptable as the trusted local-client boundary for now.
- Token auth is sufficient for the current local-network use case even though there is no multi-user identity model yet.
- Deployment in this phase means stable service/client operation, not public-cloud hosting.

## Risks
- Tokens are still static shared secrets; there is no rotation or per-client identity.
- `api_local` is broad trust. A later phase should add narrower source policies and audit logs per client.
- Public exposure still needs a reverse proxy/TLS/auth story outside this repo.

## Commands to Reproduce
```bash
python3 scripts/test_all_features.py
python3 scripts/verify_setup.py --mode service
python3 - <<'PY'
from jarvis.core.command import process_command

remote = process_command("take screenshot", source="api_remote", emit_ui=False)
print(remote.handled, remote.success, remote.action, remote.error)

local = process_command("take screenshot", source="api_local", emit_ui=False)
print(local.handled, local.success, local.action, local.error)
PY

python3 scripts/jarvis_client.py health
python3 scripts/jarvis_client.py auth-status
```

## Next Phase
Phase 08 should deepen the service platform instead of widening it:
- per-client audit trail and command history
- source-specific approval policies beyond `api_local` vs `api_remote`
- packaged deployment presets and observability hooks
