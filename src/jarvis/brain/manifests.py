"""
Agent manifest loading and specialist selection for the operator runtime.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MANIFEST_DIR = PROJECT_ROOT / "configs" / "agent-manifests"
LEGACY_MANIFEST_DIR = PROJECT_ROOT / "Jarvis_AI_Agent_Modules"


@dataclass(frozen=True)
class AgentManifest:
    id: str
    name: str
    description: str
    system_prompt: str
    goals: tuple[str, ...]
    allowed_tools: tuple[str, ...]
    model_role: str
    risk_profile: str
    delegation_rules: dict
    output_schema: dict
    enabled: bool = True

    def as_dict(self) -> dict:
        payload = asdict(self)
        payload["goals"] = list(self.goals)
        payload["allowed_tools"] = list(self.allowed_tools)
        return payload


def _clean_str(value, default="") -> str:
    text = str(value or default).strip()
    return text or str(default)


def _clean_list(value):
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _load_manifest(path: Path) -> AgentManifest:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"invalid_manifest:{path.name}")

    manifest_id = _clean_str(payload.get("id"), path.stem.lower())
    return AgentManifest(
        id=manifest_id,
        name=_clean_str(payload.get("name"), manifest_id.replace("_", " ").title()),
        description=_clean_str(payload.get("description"), "Jarvis specialist agent."),
        system_prompt=_clean_str(payload.get("system_prompt"), "Operate as a bounded Jarvis specialist."),
        goals=tuple(_clean_list(payload.get("goals"))),
        allowed_tools=tuple(_clean_list(payload.get("allowed_tools"))),
        model_role=_clean_str(payload.get("model_role"), "generalist"),
        risk_profile=_clean_str(payload.get("risk_profile"), "low"),
        delegation_rules=payload.get("delegation_rules") if isinstance(payload.get("delegation_rules"), dict) else {},
        output_schema=payload.get("output_schema") if isinstance(payload.get("output_schema"), dict) else {},
        enabled=bool(payload.get("enabled", True)),
    )


def list_agent_manifests(enabled_only=False) -> list[dict]:
    manifests = []
    candidate_dirs = [MANIFEST_DIR]
    if LEGACY_MANIFEST_DIR.exists():
        candidate_dirs.append(LEGACY_MANIFEST_DIR)

    seen_paths = set()
    for manifest_dir in candidate_dirs:
        if not manifest_dir.exists():
            continue
        for path in sorted(manifest_dir.glob("*.json")):
            resolved = path.resolve()
            if resolved in seen_paths:
                continue
            seen_paths.add(resolved)
            manifest = _load_manifest(path)
            if enabled_only and not manifest.enabled:
                continue
            manifests.append(manifest.as_dict())
    return manifests


def get_agent_manifest(agent_id: str):
    needle = _clean_str(agent_id).lower()
    for manifest in list_agent_manifests(enabled_only=False):
        if manifest["id"] == needle or manifest["name"].strip().lower() == needle:
            return manifest
    return None


def get_agent_catalog():
    manifests = list_agent_manifests(enabled_only=False)
    enabled = [item for item in manifests if item["enabled"]]
    return {
        "summary": {
            "total_agents": len(manifests),
            "enabled_agents": len(enabled),
            "specialist_agents": sum(1 for item in manifests if item["id"] != "central_operator"),
        },
        "agents": manifests,
    }


SPECIALIST_KEYWORDS = {
    "daily_planner": ("plan", "agenda", "calendar", "schedule", "reminder", "today"),
    "client_discovery": ("lead", "client", "prospect", "discovery", "upwork", "linkedin"),
    "proposal_generator": ("proposal", "pitch", "estimate", "quote", "freelance"),
    "content_creator": ("content", "post", "tweet", "social", "caption", "campaign"),
    "data_analysis": ("data", "analysis", "csv", "excel", "spreadsheet", "report"),
}


def match_specialists(goal: str) -> list[str]:
    text = _clean_str(goal).lower()
    matches = []
    for agent_id, keywords in SPECIALIST_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            matches.append(agent_id)
    return matches[:3]
