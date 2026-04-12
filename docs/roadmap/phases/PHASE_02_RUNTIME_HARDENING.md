# Phase Spec Template

## Phase ID
Phase 02 - Runtime Hardening

## Objective
Normalize how Jarvis starts and how the environment is verified so dashboard and
headless service mode are explicit, testable runtimes.

## In Scope
- Replace the single-purpose launcher with a mode-aware launcher.
- Make setup verification mode-aware for dashboard and service runtimes.
- Align headless launch flow with the normalized launcher.
- Update run documentation to match the new startup contract.

## Out of Scope
- Replacing Eel.
- Replacing the audio stack.
- Large dependency pruning across the whole repo.
- Rebuilding the frontend.

## Deliverables
- Normalized `scripts/run.py` entrypoint.
- Delegating `scripts/service_run.py` entrypoint.
- Mode-aware `scripts/verify_setup.py`.
- Updated runtime docs.

## Data/API Changes
- No user data schema changes.
- No runtime API contract changes beyond clearer startup commands.

## Risks and Mitigations
- Risk: startup logic gets more complex.
  Mitigation: keep imports lazy and route through a single launcher.
- Risk: verification becomes inaccurate by mode.
  Mitigation: separate required and optional dependency groups explicitly.

## Validation Plan
- Run setup verification for dashboard mode.
- Run setup verification for service mode.
- Run the existing comprehensive feature test.

## Exit Criteria
- `scripts/run.py` supports explicit runtime modes.
- `scripts/verify_setup.py` reports dashboard and service requirements separately.
- Runtime docs match the implemented commands.
