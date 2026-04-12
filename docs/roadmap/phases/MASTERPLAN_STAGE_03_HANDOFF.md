# Masterplan Stage 03 Handoff

## Completed
- Added a persistent companion registry with client identity, last-seen metadata, and per-client policy flags.
- Added trusted-network classification so Jarvis now distinguishes `api_local`, `api_trusted`, and `api_remote`.
- Wired companion-aware policy checks into tool execution, plugin access, API command execution, and runtime model changes.
- Added new companion API surfaces for registry inspection, self-registration, and local-admin policy updates.
- Exposed companion state through the dashboard runtime panel, runtime status, and the supported client CLI.
- Updated service verification and feature tests to validate trusted-companion policy behavior.

## Decisions
- Untrusted remote clients are observe-only regardless of stored policy to keep the network boundary fail-safe.
- Trusted-network companions can be promoted to desktop control, but confirmation-gated power actions remain blocked remotely.
- Companion management is local-admin only for policy changes; remote companions can identify themselves but not edit policy.

## Assumptions
- Client identity is primarily carried through `X-Jarvis-Client-Id` and the CLI defaults will supply it.
- Trusted-network use remains LAN-focused and is configured explicitly through `JARVIS_TRUSTED_NETWORKS`.
- SQLite remains sufficient for companion registry scale at the current single-owner deployment level.

## Risks
- Companion policy is still simple boolean gating; it is not yet a typed per-tool approval system.
- There is no native phone companion yet, only a stronger API/CLI contract for future clients.
- Dashboard density continues to increase, so Stage 04 or 05 should likely rationalize panel layout on smaller screens.

## Commands to Reproduce
```bash
python3 -m py_compile \
  jarvis/api/boundary.py \
  jarvis/api/local_api.py \
  jarvis/runtime/clients.py \
  jarvis/core/tool_policy.py \
  scripts/jarvis_client.py

python3 scripts/test_all_features.py
python3 scripts/verify_setup.py --mode service

python3 -c "from jarvis.runtime.clients import register_client, resolve_client_context; from jarvis.core.command import process_command; cid='stage3-smoke'; register_client(cid, source='api_trusted', client_host='192.168.1.77', label='Stage3 Smoke'); ctx=resolve_client_context(client_id=cid, source='api_trusted', client_host='192.168.1.77'); print(process_command('what time is it', source='api_trusted', emit_ui=False, audit_context={'client_id': cid, 'client_host': '192.168.1.77'}, client_context=ctx)); print(process_command('take screenshot', source='api_trusted', emit_ui=False, audit_context={'client_id': cid, 'client_host': '192.168.1.77'}, client_context=ctx))"

python3 scripts/jarvis_client.py clients
python3 scripts/jarvis_client.py register-client
```

## Next Stage
Masterplan Stage 04 should turn the stronger service boundary into a broader automation platform:
- provider adapters and integration connectors
- longer multi-step workflows
- browser/home/calendar integrations
- event-driven automation chains
