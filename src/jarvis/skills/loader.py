"""
Load bundled and user-defined skills.
"""

from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field

try:
    import yaml
except ImportError:  # pragma: no cover - exercised in dependency-light environments
    yaml = None
from jarvis.services.paths import get_jarvis_user_home


_USER_SKILLS_DIR = os.path.join(get_jarvis_user_home(), "skills")
_BUNDLED_SKILLS_DIR = os.path.join(os.path.dirname(__file__), "bundled")

_BUNDLED_SKILL_DEFAULTS = {
    "batch": {
        "description": "Break a large task into parallel sub-problems and merge the result.",
        "when_to_use": "Use when the task can be split into multiple independent workstreams.",
        "allowed_tools": ["tool_search", "brief", "smart_todo"],
        "body": "Break the request into independent workstreams, define verification points, and summarize the merged result.",
    },
    "loop": {
        "description": "Create a recurring check or scheduled follow-up.",
        "when_to_use": "Use when the user wants a repeated check or periodic task.",
        "allowed_tools": ["brief", "smart_todo"],
        "body": "Turn the request into a scheduler job with a clear interval, stop condition, and reporting format.",
    },
    "remember": {
        "description": "Capture something into working or permanent memory.",
        "when_to_use": "Use when the user wants Jarvis to remember something explicitly.",
        "allowed_tools": ["brief"],
        "body": "Classify the memory as temporary, session, or permanent and store it cleanly.",
    },
    "skillify": {
        "description": "Convert a repeated workflow into a reusable skill definition.",
        "when_to_use": "Use when a conversation or task should become a SKILL.md workflow.",
        "allowed_tools": ["brief"],
        "body": "Summarize the workflow into frontmatter plus a clear step-by-step body.",
    },
    "debug": {
        "description": "Run a structured debugging session.",
        "when_to_use": "Use when something is broken and the user wants root-cause analysis.",
        "allowed_tools": ["smart_grep", "smart_read_file", "brief"],
        "body": "State symptoms, isolate likely causes, choose checks in order, then verify the fix.",
    },
    "stuck": {
        "description": "Help think through a blocked task.",
        "when_to_use": "Use when progress is blocked by ambiguity or competing approaches.",
        "allowed_tools": ["brief"],
        "body": "Clarify the objective, identify the true blocker, and suggest the minimum path forward.",
    },
    "verify": {
        "description": "Verify that work meets explicit success criteria.",
        "when_to_use": "Use when the user wants proof that an implementation is correct.",
        "allowed_tools": ["smart_run_command", "smart_read_file", "brief"],
        "body": "Translate the task into checks, run the checks in order, and report pass/fail evidence.",
    },
    "verifyContent": {
        "description": "Verify the quality or accuracy of content.",
        "when_to_use": "Use when content needs factual or stylistic validation.",
        "allowed_tools": ["smart_web_search", "smart_summarize", "brief"],
        "body": "Check accuracy, consistency, tone, and missing context before approving the content.",
    },
    "simplify": {
        "description": "Review a build result and simplify it.",
        "when_to_use": "Use after implementation when cleanup or simplification is needed.",
        "allowed_tools": ["smart_read_file", "brief"],
        "body": "Find complexity that can be removed without changing behavior and propose the simpler version.",
    },
    "scheduleRemoteAgents": {
        "description": "Schedule remote automation or n8n-style workflows.",
        "when_to_use": "Use when a remote workflow should run on a timer or trigger.",
        "allowed_tools": ["brief"],
        "body": "Define the remote trigger, schedule, payload, and reporting expectations.",
    },
    "updateConfig": {
        "description": "Update Jarvis configuration safely.",
        "when_to_use": "Use when the user wants config changes applied consistently.",
        "allowed_tools": ["config_tool", "brief"],
        "body": "Map the requested change to config keys and explain side effects before writing.",
    },
    "claudeApi": {
        "description": "Structure an external Claude-style API request.",
        "when_to_use": "Use when the user wants a remote model call designed or prepared.",
        "allowed_tools": ["synthetic_output", "brief"],
        "body": "Design the request shape, tool policy, and expected structured response.",
    },
    "loremIpsum": {
        "description": "Generate placeholder content.",
        "when_to_use": "Use when filler copy is needed quickly.",
        "allowed_tools": ["synthetic_output"],
        "body": "Generate concise placeholder content matching the requested style and length.",
    },
    "keybindings": {
        "description": "Manage keybinding-style command patterns.",
        "when_to_use": "Use when the user wants shortcut-friendly command conventions.",
        "allowed_tools": ["config_tool", "brief"],
        "body": "Define or update the shortcut mapping with clear collisions and defaults.",
    },
    "claudeInChrome": {
        "description": "Coordinate browser-assisted workflows.",
        "when_to_use": "Use when the browser is part of the workflow execution.",
        "allowed_tools": ["smart_web_fetch", "smart_web_search", "brief"],
        "body": "Plan the browser interaction, required pages, and expected outputs before acting.",
    },
}


@dataclass
class SkillDefinition:
    name: str
    description: str
    when_to_use: str = ""
    allowed_tools: list[str] = field(default_factory=list)
    argument_hint: str = ""
    arguments: list[str] = field(default_factory=list)
    context: str = "default"
    approval_policy: str = "auto"
    requires_plan_mode: bool = False
    remote_targets: list[str] = field(default_factory=list)
    body: str = ""
    source: str = "bundled"
    path: str | None = None

    def as_dict(self) -> dict:
        return asdict(self)


def _normalize_meta_keys(meta: dict) -> dict:
    normalized = {}
    for key, value in dict(meta or {}).items():
        clean_key = str(key or "").strip().replace("-", "_")
        if clean_key:
            normalized[clean_key] = value
    return normalized


def _parse_scalar(value: str):
    clean = str(value or "").strip()
    lowered = clean.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    return clean.strip("\"'")


def _fallback_parse_frontmatter(frontmatter: str) -> dict:
    parsed: dict[str, object] = {}
    current_list_key: str | None = None
    for raw_line in str(frontmatter or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("- ") and current_list_key:
            parsed.setdefault(current_list_key, [])
            parsed[current_list_key].append(_parse_scalar(line[2:]))
            continue

        current_list_key = None
        if ":" not in line:
            continue

        key, value = line.split(":", 1)
        clean_key = str(key or "").strip().replace("-", "_")
        clean_value = str(value or "").strip()
        if not clean_key:
            continue
        if not clean_value:
            parsed[clean_key] = []
            current_list_key = clean_key
            continue
        parsed[clean_key] = _parse_scalar(clean_value)
    return parsed


def _load_frontmatter(frontmatter: str) -> dict:
    if yaml is not None:
        loaded = yaml.safe_load(frontmatter) or {}
        if isinstance(loaded, dict):
            return _normalize_meta_keys(loaded)
        return {}
    return _fallback_parse_frontmatter(frontmatter)


def _as_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    clean = str(value).strip()
    return [clean] if clean else []


def _parse_skill_markdown(path: str, source: str) -> SkillDefinition | None:
    with open(path, "r", encoding="utf-8") as handle:
        content = handle.read()
    if not content.strip():
        return None
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) == 3:
            _, frontmatter, body = parts
            meta = _load_frontmatter(frontmatter)
        else:
            meta = {}
            body = content
    else:
        meta = {}
        body = content
    name = str(meta.get("name") or os.path.basename(os.path.dirname(path))).strip()
    return SkillDefinition(
        name=name,
        description=str(meta.get("description") or "").strip(),
        when_to_use=str(meta.get("when_to_use") or "").strip(),
        allowed_tools=_as_list(meta.get("allowed_tools")),
        argument_hint=str(meta.get("argument_hint") or "").strip(),
        arguments=_as_list(meta.get("arguments")),
        context=str(meta.get("context") or "default").strip() or "default",
        approval_policy=str(meta.get("approval_policy") or "auto").strip() or "auto",
        requires_plan_mode=bool(meta.get("requires_plan_mode", False)),
        remote_targets=_as_list(meta.get("remote_targets")),
        body=body.strip(),
        source=source,
        path=path,
    )


def _bundled_defaults() -> list[SkillDefinition]:
    items = []
    for name, payload in sorted(_BUNDLED_SKILL_DEFAULTS.items()):
        items.append(
            SkillDefinition(
                name=name,
                description=payload["description"],
                when_to_use=payload.get("when_to_use", ""),
                allowed_tools=list(payload.get("allowed_tools", [])),
                body=payload.get("body", ""),
                source="bundled",
                path=None,
            )
        )
    return items


def load_skills() -> list[SkillDefinition]:
    skills: dict[str, SkillDefinition] = {item.name: item for item in _bundled_defaults()}
    for base_path, source in ((_BUNDLED_SKILLS_DIR, "bundled"), (_USER_SKILLS_DIR, "user")):
        if not os.path.isdir(base_path):
            continue
        for entry in sorted(os.listdir(base_path)):
            skill_path = os.path.join(base_path, entry, "SKILL.md")
            if not os.path.isfile(skill_path):
                continue
            parsed = _parse_skill_markdown(skill_path, source=source)
            if parsed is not None:
                skills[parsed.name] = parsed
    return list(skills.values())


def list_skills() -> list[dict]:
    return [item.as_dict() for item in load_skills()]


def get_skill(skill_name: str) -> SkillDefinition | None:
    needle = str(skill_name or "").strip().lower()
    for item in load_skills():
        if item.name.lower() == needle:
            return item
    return None

