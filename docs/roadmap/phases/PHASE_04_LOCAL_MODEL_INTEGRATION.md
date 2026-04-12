# Phase Spec Template

## Phase ID
Phase 04 - Local Model Integration

## Objective
Bind Jarvis to the actual locally installed Ollama models on the laptop instead
of relying on a stale hard-coded default.

## In Scope
- Detect installed Ollama models from the local API when reachable.
- Fall back to local `.ollama` manifests when the API is unavailable.
- Prefer the discovered local coding models for Jarvis.
- Reuse the resolved model across chat, intent, streaming, code assistant, and
  verification flows.

## Out of Scope
- Cloud model migration.
- Realtime voice stack replacement.
- Full tool-bus decomposition.

## Deliverables
- `jarvis/ai/ollama_runtime.py`
- Config aligned to the local installed model set
- Runtime and verification paths that report the resolved local model

## Data/API Changes
- Setup verification now reports detected local Ollama models.
- Local API health may expose local model metadata in a later phase, not this one.

## Risks and Mitigations
- Risk: local Ollama API may not be reachable from every runtime.
  Mitigation: fall back to manifest-based detection.
- Risk: installed model aliases may differ by machine.
  Mitigation: preserve `JARVIS_OLLAMA_MODEL` as an explicit override.

## Validation Plan
- Verify local model detection from filesystem.
- Run the comprehensive feature test.
- Run service verification and confirm model reporting.

## Exit Criteria
- Jarvis no longer depends on `llama3.2:3b` as the baked-in local default.
- Discovered local models are visible in verification output.
- Chat and intent paths resolve the same Ollama model helper.
