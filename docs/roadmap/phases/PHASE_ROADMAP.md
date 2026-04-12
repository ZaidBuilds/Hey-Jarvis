# Jarvis Phase Roadmap

## Phase 01 - Repo Intake and Integration Mapping
- Status: done
- Scope: baseline audit, reference repo selection, integration map, resumable roadmap

## Phase 02 - Runtime Hardening
- Status: done
- Scope: startup normalization, verification paths, dashboard/service runtime contract

## Phase 03 - Voice Core Refactor
- Status: done
- Scope: wake word, offline voice, UI bridge, structured command entrypoint

## Phase 04 - Local Model Integration
- Status: done
- Scope: local Ollama model detection, shared model resolution, laptop-specific default model wiring

## Phase 05 - Runtime Surfaces
- Status: done
- Scope: runtime status helpers, model visibility/selection, tool metadata surfaces in dashboard and local API

## Phase 06 - Tool Execution Boundaries
- Status: done
- Scope: explicit tool contracts, source-aware policy checks, dedicated tool executor, plugin permission enforcement

## Phase 07 - Multi-Device and Deployment
- Status: done
- Scope: authenticated client/server boundaries, remote-safe policy controls, packaging and deployment flow
- Out of scope: public internet exposure without auth, approval model, and observability

## Phase 08 - Client Audit and Observability
- Status: done
- Scope: per-client audit trail, command history, approval hooks, metrics/log surfaces for the service runtime
- Out of scope: full multi-user RBAC and public SaaS hosting

## Phase 09 - Approval Queue and Workflow Reliability
- Status: next
- Scope: approval queue/state transitions, replayable command traces, workflow-level reliability guards
- Out of scope: public cloud hosting, external observability stack, and multi-user tenancy
