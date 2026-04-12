# Jarvis Repo Map

## Root Layout

- `jarvis/`: application package
- `frontend/`: dashboard HTML, CSS, JS, and assets
- `scripts/`: operational scripts grouped by purpose
- `configs/`: manifests and project structure metadata
- `data/`: local models, auth data, and DB state
- `docs/`: architecture, guides, roadmap, and archive docs
- `logs/`: runtime logs
- `research/reference-repos/`: external reference repos
- `Start.bat`: primary Windows launcher for dashboard, service, and verify modes

## Canonical Command

- `python -m jarvis`: default cross-platform startup command
- `python scripts/run.py --mode <dashboard|service|verify>`: normalized runtime launcher

## Jarvis Package Layout

- `jarvis/core/`: command routing, memory, tool policy, orchestration
- `jarvis/voice/`: real STT, TTS, and wake-word implementations
- `jarvis/tools/`: real browser, filesystem, desktop, and workflow actions
- `jarvis/agents/`: classify, plan, execute, and format request handling
- `jarvis/ai/`: AI prompting and streaming helpers
- `jarvis/models/`: backend selection and model adapters
- `jarvis/runtime/`: planner, status, integrations, observability, UI bridge
- `jarvis/plugins/`: user-facing daily-life capabilities
- `jarvis/api/`, `jarvis/service/`, `jarvis/ui/`: runtime surfaces
- `jarvis/system/`, `jarvis/stt/`, `jarvis/tts/`, `jarvis/wakeword/`, `jarvis/operator/`: compatibility layers kept for legacy imports

## Scripts Layout

- `scripts/runtime/`: actual launcher, verifier, service runner, and API client
- `scripts/testing/`: smoke tests and API test helpers
- `scripts/setup/`: Windows service and Android device setup scripts
- `scripts/*.py`: thin wrappers kept so existing commands still work

## Docs Layout

- `docs/architecture/`: repo map, implementation status, walkthrough, integration map
- `docs/guides/`: testing and commands guides
- `docs/roadmap/`: master plan and phase handoffs
- `docs/archive/`: older historical notes

## Structure Manifest

- `configs/project-structure.json`: machine-readable map of the repo layers

## Clean Start Commands

Windows:

```powershell
.\Start.bat
```

WSL / bash:

```bash
python3 scripts/run.py --mode dashboard
```

## Verification Commands

Windows:

```powershell
.\Start.bat verify --verify-mode all
```

WSL / bash:

```bash
python3 scripts/run.py --mode verify --verify-mode all
```
