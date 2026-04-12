# Phase Spec Template

## Phase ID
Phase 01 - Repo Intake and Integration Mapping

## Objective
Turn the current Jarvis repo into a phase-driven project with a documented baseline, curated external reference repos, and an integration map for the next implementation phases.

## In Scope
- Audit the current repo structure and runtime shape.
- Select GitHub repos that are realistically useful for this project.
- Clone selected repos into a local reference area without merging their code.
- Document where each external repo fits into this Jarvis codebase.
- Define the next phases with acceptance gates.

## Out of Scope
- Large-scale code migration from external repos.
- Replacing the frontend stack in this phase.
- Shipping a new production voice pipeline in this phase.
- Deep refactors outside the intake and mapping work.

## Deliverables
- Phase 1 spec document.
- Local `research/reference-repos/` area with curated external repos.
- Integration map describing candidate reuse areas.
- Phased roadmap with scope and exit criteria.

## Data/API Changes
- No production API changes in this phase.
- Documentation-only additions plus local reference repos.

## Risks and Mitigations
- Risk: cloning large repos adds noise.
  Mitigation: use shallow clones and keep them under a dedicated reference directory.
- Risk: external repos may not match the current architecture.
  Mitigation: document them as references first, not as direct dependencies.
- Risk: phase scope expands into premature integration.
  Mitigation: no cross-repo code merge in Phase 1.

## Validation Plan
- Confirm selected repos clone successfully.
- Confirm new docs exist and reference valid local paths.
- Confirm current Jarvis tests still run after Phase 1 file additions.

## Exit Criteria
- Phase 1 reference repos are present locally.
- Integration map is committed to the project tree.
- Next phases are documented with clear scope boundaries.
