"""
Policy evaluation for built-in tools and plugins.
"""

from __future__ import annotations

from dataclasses import dataclass

from jarvis.config import ALLOW_NETWORK
from jarvis.core.tool_contracts import get_tool_contract


REMOTE_MUTATION_PERMISSIONS = {
    "camera",
    "clipboard",
    "desktop_automation",
    "display_control",
    "filesystem",
    "power",
    "process_control",
    "security",
    "workflow",
}


@dataclass(frozen=True)
class ToolAccessDecision:
    allowed: bool
    reason: str | None = None


def _normalize_source(source: str) -> str:
    return str(source or "unknown").strip().lower() or "unknown"


def _deny(message: str) -> ToolAccessDecision:
    return ToolAccessDecision(allowed=False, reason=message)


def _client_flag(client_context, key: str, default=False) -> bool:
    if client_context is None:
        return bool(default)
    if isinstance(client_context, dict):
        return bool(client_context.get(key, default))
    return bool(getattr(client_context, key, default))


def _api_capability_default(source: str, key: str):
    normalized = _normalize_source(source)
    if normalized == "api_local":
        return {
            "allow_commands": True,
            "allow_desktop": True,
            "allow_sensitive": True,
            "allow_runtime_control": True,
            "blocked": False,
        }.get(key, False)
    if normalized == "api_trusted":
        return {
            "allow_commands": True,
            "allow_desktop": False,
            "allow_sensitive": False,
            "allow_runtime_control": False,
            "blocked": False,
        }.get(key, False)
    return False


def _check_permissions(
    label: str,
    permissions: list[str] | tuple[str, ...],
    source: str,
    risk_level: str = "low",
    requires_confirmation: bool = False,
    allowed_sources: list[str] | tuple[str, ...] | None = None,
    client_context=None,
) -> ToolAccessDecision:
    normalized_source = _normalize_source(source)
    allowed_sources = tuple(str(item).strip().lower() for item in (allowed_sources or ()) if str(item).strip())
    permissions = tuple(str(item).strip().lower() for item in (permissions or ()) if str(item).strip())

    if allowed_sources and normalized_source not in allowed_sources:
        return _deny(f"{label} is not allowed from the {normalized_source} channel.")

    if "network" in permissions and not ALLOW_NETWORK:
        return _deny(f"{label} is blocked because network access is disabled.")

    if normalized_source.startswith("api_") and _client_flag(client_context, "blocked", _api_capability_default(source, "blocked")):
        return _deny(f"{label} is blocked for this companion profile.")

    if normalized_source in {"api", "api_remote"}:
        if requires_confirmation:
            return _deny(f"{label} requires local confirmation and is blocked for API clients.")
        if any(permission in REMOTE_MUTATION_PERMISSIONS for permission in permissions):
            return _deny(f"{label} is blocked for untrusted remote clients.")
        if risk_level in {"high", "critical"}:
            return _deny(f"{label} is classified as {risk_level} risk and is blocked for untrusted remote clients.")

    if normalized_source in {"api_local", "api_trusted"}:
        desktop_permissions = {
            "clipboard",
            "desktop_automation",
            "display_control",
            "filesystem",
            "process_control",
            "workflow",
        }
        sensitive_permissions = {"camera", "power", "security"}
        allow_desktop = _client_flag(client_context, "allow_desktop", _api_capability_default(source, "allow_desktop"))
        allow_sensitive = _client_flag(client_context, "allow_sensitive", _api_capability_default(source, "allow_sensitive"))

        if normalized_source == "api_trusted" and requires_confirmation:
            return _deny(f"{label} requires local confirmation and is blocked for trusted network companions.")

        if any(permission in sensitive_permissions for permission in permissions) and not allow_sensitive:
            return _deny(f"{label} requires sensitive-control permission for this companion.")

        if any(permission in desktop_permissions for permission in permissions) and not allow_desktop:
            return _deny(f"{label} requires desktop-control permission for this companion.")

        if normalized_source == "api_trusted" and risk_level == "critical":
            return _deny(f"{label} is critical risk and is blocked for trusted network companions.")

    return ToolAccessDecision(allowed=True)


def evaluate_tool_access(action: str, source: str = "unknown", client_context=None) -> ToolAccessDecision:
    contract = get_tool_contract(action)
    if contract is None:
        return _deny(f"Action '{action}' is not registered as an executable Jarvis tool.")

    return _check_permissions(
        label=contract.description,
        permissions=contract.permissions,
        source=source,
        risk_level=contract.risk_level,
        requires_confirmation=contract.requires_confirmation,
        allowed_sources=contract.allowed_sources,
        client_context=client_context,
    )


def evaluate_plugin_access(plugin, source: str = "unknown", client_context=None) -> ToolAccessDecision:
    label = f"Plugin '{getattr(plugin, 'name', 'unknown')}'"
    permissions = getattr(plugin, "permissions", []) or []
    risk_level = getattr(plugin, "risk_level", "low") or "low"
    allowed_sources = getattr(plugin, "allowed_sources", ()) or ()
    return _check_permissions(
        label=label,
        permissions=permissions,
        source=source,
        risk_level=risk_level,
        allowed_sources=allowed_sources,
        client_context=client_context,
    )
