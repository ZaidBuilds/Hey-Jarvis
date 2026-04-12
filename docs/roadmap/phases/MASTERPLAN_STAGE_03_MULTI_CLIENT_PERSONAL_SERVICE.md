# Masterplan Stage 03 Multi-Client Personal Service

## Phase ID
Masterplan Stage 03 - Multi-Client Personal Service

## Objective
Turn Jarvis from a single-endpoint local assistant into a companion-aware
personal service by adding persistent client profiles, trusted-network
classification, and client-specific permission enforcement across the API,
runtime, and dashboard surfaces.

## In Scope
- Add a persistent companion registry for client identity, last-seen metadata, and policy flags.
- Classify API clients as `api_local`, `api_trusted`, or `api_remote` using trusted-network rules.
- Enforce client-specific command, desktop, sensitive-control, and runtime-model permissions.
- Expose companion state through the local API, dashboard runtime panel, and client CLI.
- Add a local-admin path to manage companion policy without editing the database manually.

## Out of Scope
- Native mobile app or desktop app packaging.
- Internet/cloud relay, push messaging, or WAN-safe transport.
- Multi-user accounts, tenant isolation, or OAuth-style identity.
- Stage 04 provider integrations such as Home Assistant, browser agents, or calendar/email adapters.

## Deliverables
- `jarvis/runtime/clients.py`
- `client_profiles` persistence in `jarvis/database/memory_db.py`
- trusted-network boundary helpers in `jarvis/api/boundary.py`
- companion-aware API policy in `jarvis/api/local_api.py`
- client-aware tool and plugin access checks
- companion surfaces in dashboard runtime panel and `jarvis_client.py`
- Stage 03 tests, docs, and roadmap update

## Data/API Changes
- new `client_profiles` table in SQLite
- new `GET /clients`
- new `POST /clients/register`
- new `POST /clients/policy` (local-admin only)
- new Eel surface: `get_client_registry_ui(limit=...)`
- new CLI commands:
  - `python scripts/jarvis_client.py clients`
  - `python scripts/jarvis_client.py register-client`
  - `python scripts/jarvis_client.py set-client-policy ...`
- new config:
  - `JARVIS_TRUSTED_NETWORKS`

## Risks and Mitigations
- Risk: remote execution becomes less safe when multi-client support is added.
  Mitigation: untrusted remote companions are clamped to observe-only, and trusted-network companions still need explicit per-client elevation for desktop control.
- Risk: client policy becomes invisible to the user.
  Mitigation: expose the companion registry in API, CLI, runtime status, and dashboard.
- Risk: API behavior changes break older clients.
  Mitigation: loopback/local behavior remains permissive by default, and companion identity is only required for non-local command execution.

## Validation Plan
- compile changed Python modules
- run comprehensive feature tests
- run service verification
- smoke-test trusted companion read-only vs desktop-denied behavior

## Exit Criteria
- Jarvis persists companion profiles and updates last-seen state automatically
- trusted-network companions are distinct from untrusted remote clients
- client policy affects command, desktop, and runtime-control behavior
- companion state is inspectable from dashboard, API, and CLI
- Stage 3 has spec, tests, handoff, and roadmap continuity
