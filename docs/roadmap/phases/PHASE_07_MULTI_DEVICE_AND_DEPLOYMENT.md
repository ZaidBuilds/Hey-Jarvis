# Phase 07 Multi-Device and Deployment

## Phase ID
Phase 07 - Multi-Device and Deployment

## Objective
Make Jarvis usable as a service boundary instead of just a local Python process
by hardening the local API, distinguishing loopback vs remote clients, and
providing a supported authenticated client path plus deployment/run guidance.

## In Scope
- Add shared local API boundary helpers for host, port, auth, and source classification.
- Make the local API configurable and safe for loopback or remote binds.
- Split API request sources into `api_local` and `api_remote`.
- Add a supported client CLI for health, runtime, tools, commands, and model selection.
- Extend runtime/verification/docs with API boundary and deployment details.

## Out of Scope
- Public internet exposure, TLS termination, or reverse proxy setup.
- Multi-user accounts, token rotation, or OAuth.
- Full remote session UI.

## Deliverables
- `jarvis/api/boundary.py`
- configurable API host/port/auth in runtime config
- authenticated `scripts/jarvis_client.py`
- verification checks for unsafe remote binding
- updated run/deployment documentation

## Data/API Changes
- new `GET /auth/status`
- `GET /health` now reports auth and boundary metadata
- `GET /runtime` and `GET /tools` can require auth
- command responses now carry `request_source`

## Risks and Mitigations
- Risk: remote bind exposes an unauthenticated control surface.
  Mitigation: reject non-loopback binds unless `JARVIS_LOCAL_API_TOKEN` is set.
- Risk: all API clients share the same trust level.
  Mitigation: classify requests as `api_local` or `api_remote` before policy evaluation.
- Risk: service usage remains undocumented even after the API is hardened.
  Mitigation: add a supported client CLI and update the run/deployment docs.

## Validation Plan
- run comprehensive feature tests
- run service verification
- smoke-test `api_remote` denial and `api_local` execution path

## Exit Criteria
- service API host/port/auth are configurable and validated
- remote clients are distinguishable from loopback clients
- a supported authenticated client is present in the repo
- deployment/run docs describe the service boundary accurately
