"""
Persistent companion client registry and client-aware execution context.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime

from jarvis.services.boundary import classify_api_source, get_network_tier
from jarvis.core.logger import logger
from jarvis.database.memory_db import get_connection


def _now() -> str:
    return datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")


def _normalize_text(value) -> str:
    return str(value or "").strip()


def _normalize_source(source: str | None, client_host: str | None = None) -> str:
    raw = _normalize_text(source).lower()
    if raw == "api":
        return "api_remote"
    if raw:
        return raw
    return classify_api_source(client_host)


def _bool_flag(value, default=False) -> bool:
    if value is None:
        return bool(default)
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _load_metadata(raw_value) -> dict:
    if not raw_value:
        return {}
    try:
        payload = json.loads(raw_value)
    except (TypeError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _infer_companion_type(source: str) -> str:
    normalized = _normalize_text(source).lower()
    if normalized.startswith("api_"):
        return "companion"
    if normalized in {"ui", "voice", "offline"}:
        return "local"
    return "assistant"


def _default_policy_for_source(source: str) -> dict:
    normalized = _normalize_text(source).lower()
    if normalized == "api_local":
        return {
            "allow_commands": True,
            "allow_desktop": True,
            "allow_sensitive": False,
            "allow_runtime_control": True,
            "blocked": False,
        }
    if normalized == "api_trusted":
        return {
            "allow_commands": True,
            "allow_desktop": False,
            "allow_sensitive": False,
            "allow_runtime_control": False,
            "blocked": False,
        }
    if normalized == "api_remote":
        return {
            "allow_commands": False,
            "allow_desktop": False,
            "allow_sensitive": False,
            "allow_runtime_control": False,
            "blocked": False,
        }
    return {
        "allow_commands": True,
        "allow_desktop": True,
        "allow_sensitive": True,
        "allow_runtime_control": True,
        "blocked": False,
    }


def _derive_access_mode(flags: dict) -> str:
    if flags.get("blocked"):
        return "blocked"
    if flags.get("allow_sensitive") or (flags.get("allow_desktop") and flags.get("allow_runtime_control")):
        return "control"
    if flags.get("allow_commands"):
        return "assist"
    return "observe"


def _effective_policy_for_source(flags: dict, source: str) -> dict:
    blocked = bool(flags.get("blocked"))
    normalized = _normalize_text(source).lower()
    effective = {
        "allow_commands": bool(flags.get("allow_commands")) and not blocked,
        "allow_desktop": bool(flags.get("allow_desktop")) and not blocked,
        "allow_sensitive": bool(flags.get("allow_sensitive")) and not blocked,
        "allow_runtime_control": bool(flags.get("allow_runtime_control")) and not blocked,
        "blocked": blocked,
    }

    if normalized == "api_remote":
        effective.update(
            {
                "allow_commands": False,
                "allow_desktop": False,
                "allow_sensitive": False,
                "allow_runtime_control": False,
            }
        )
    elif normalized == "api_trusted":
        # Trusted-network clients can be elevated per companion profile,
        # but only explicit companion policy grants desktop/runtime control.
        effective["allow_sensitive"] = effective["allow_sensitive"] and effective["allow_desktop"]

    if not effective["allow_desktop"]:
        effective["allow_sensitive"] = False

    return effective


@dataclass(frozen=True)
class ClientExecutionContext:
    client_id: str | None
    label: str
    companion_type: str
    platform: str
    source: str
    client_host: str | None
    network_tier: str
    registered: bool
    blocked: bool
    configured_access_mode: str
    effective_access_mode: str
    allow_commands: bool
    allow_desktop: bool
    allow_sensitive: bool
    allow_runtime_control: bool
    last_seen_at: str | None = None
    registered_at: str | None = None
    last_command_at: str | None = None
    command_count: int = 0
    recent_command_count: int = 0
    success_rate: float = 0.0

    def as_dict(self) -> dict:
        return asdict(self)


def _fetch_client_row(client_id: str | None):
    client_id = _normalize_text(client_id)
    if not client_id:
        return None
    conn = get_connection()
    try:
        return conn.execute(
            """SELECT client_id, label, companion_type, platform,
                      allow_commands, allow_desktop, allow_sensitive, allow_runtime_control,
                      blocked, notes, metadata, registered_at, last_seen_at,
                      last_source, last_host, last_network_tier
               FROM client_profiles
               WHERE client_id = ?""",
            (client_id,),
        ).fetchone()
    finally:
        conn.close()


def _client_flags_from_row(row, defaults: dict) -> dict:
    if not row:
        return dict(defaults)
    return {
        "allow_commands": _bool_flag(row["allow_commands"], defaults.get("allow_commands")),
        "allow_desktop": _bool_flag(row["allow_desktop"], defaults.get("allow_desktop")),
        "allow_sensitive": _bool_flag(row["allow_sensitive"], defaults.get("allow_sensitive")),
        "allow_runtime_control": _bool_flag(row["allow_runtime_control"], defaults.get("allow_runtime_control")),
        "blocked": _bool_flag(row["blocked"], defaults.get("blocked")),
    }


def register_client(
    client_id: str,
    source: str = "unknown",
    client_host: str | None = None,
    label: str | None = None,
    companion_type: str | None = None,
    platform: str | None = None,
    metadata: dict | None = None,
):
    client_id = _normalize_text(client_id)
    if not client_id:
        raise ValueError("missing_client_id")

    normalized_source = _normalize_source(source, client_host=client_host)
    defaults = _default_policy_for_source(normalized_source)
    existing = _fetch_client_row(client_id)
    flags = _client_flags_from_row(existing, defaults)
    network_tier = get_network_tier(client_host)
    metadata_payload = _load_metadata(existing["metadata"] if existing else None)
    if metadata:
        metadata_payload.update({k: v for k, v in metadata.items() if v not in (None, "")})

    label_value = _normalize_text(label) or (existing["label"] if existing else "") or client_id
    companion_value = (
        _normalize_text(companion_type)
        or (existing["companion_type"] if existing else "")
        or _infer_companion_type(normalized_source)
    )
    platform_value = _normalize_text(platform) or (existing["platform"] if existing else "")
    last_seen_at = _now()

    conn = get_connection()
    try:
        if existing:
            conn.execute(
                """UPDATE client_profiles
                   SET label = ?, companion_type = ?, platform = ?,
                       allow_commands = ?, allow_desktop = ?, allow_sensitive = ?,
                       allow_runtime_control = ?, blocked = ?, metadata = ?,
                       last_seen_at = ?, last_source = ?, last_host = ?, last_network_tier = ?
                   WHERE client_id = ?""",
                (
                    label_value,
                    companion_value,
                    platform_value,
                    1 if flags["allow_commands"] else 0,
                    1 if flags["allow_desktop"] else 0,
                    1 if flags["allow_sensitive"] else 0,
                    1 if flags["allow_runtime_control"] else 0,
                    1 if flags["blocked"] else 0,
                    json.dumps(metadata_payload) if metadata_payload else None,
                    last_seen_at,
                    normalized_source,
                    _normalize_text(client_host) or None,
                    network_tier,
                    client_id,
                ),
            )
        else:
            conn.execute(
                """INSERT INTO client_profiles (
                       client_id, label, companion_type, platform,
                       allow_commands, allow_desktop, allow_sensitive, allow_runtime_control,
                       blocked, metadata, registered_at, last_seen_at, last_source, last_host, last_network_tier
                   ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    client_id,
                    label_value,
                    companion_value,
                    platform_value,
                    1 if flags["allow_commands"] else 0,
                    1 if flags["allow_desktop"] else 0,
                    1 if flags["allow_sensitive"] else 0,
                    1 if flags["allow_runtime_control"] else 0,
                    1 if flags["blocked"] else 0,
                    json.dumps(metadata_payload) if metadata_payload else None,
                    last_seen_at,
                    last_seen_at,
                    normalized_source,
                    _normalize_text(client_host) or None,
                    network_tier,
                ),
            )
        conn.commit()
    except Exception as e:
        logger.error(f"Failed to register client '{client_id}': {e}")
        raise
    finally:
        conn.close()

    try:
        from jarvis.services.events import emit_event

        emit_event(
            "client.registered",
            source=normalized_source,
            payload={
                "client_id": client_id,
                "label": label_value,
                "network_tier": network_tier,
                "companion_type": companion_value,
            },
            apply_rules=False,
        )
    except Exception:
        pass

    return get_client_profile(client_id, source=normalized_source, client_host=client_host)


def update_client_policy(
    client_id: str,
    allow_commands=None,
    allow_desktop=None,
    allow_sensitive=None,
    allow_runtime_control=None,
    blocked=None,
    label: str | None = None,
    companion_type: str | None = None,
    platform: str | None = None,
    notes: str | None = None,
):
    client_id = _normalize_text(client_id)
    if not client_id:
        raise ValueError("missing_client_id")

    existing = _fetch_client_row(client_id)
    if not existing:
        register_client(client_id, source="api_remote")
        existing = _fetch_client_row(client_id)

    defaults = _default_policy_for_source(existing["last_source"] if existing else "api_remote")
    flags = _client_flags_from_row(existing, defaults)
    updated_flags = {
        "allow_commands": _bool_flag(allow_commands, flags["allow_commands"]) if allow_commands is not None else flags["allow_commands"],
        "allow_desktop": _bool_flag(allow_desktop, flags["allow_desktop"]) if allow_desktop is not None else flags["allow_desktop"],
        "allow_sensitive": _bool_flag(allow_sensitive, flags["allow_sensitive"]) if allow_sensitive is not None else flags["allow_sensitive"],
        "allow_runtime_control": _bool_flag(allow_runtime_control, flags["allow_runtime_control"]) if allow_runtime_control is not None else flags["allow_runtime_control"],
        "blocked": _bool_flag(blocked, flags["blocked"]) if blocked is not None else flags["blocked"],
    }

    if not updated_flags["allow_desktop"]:
        updated_flags["allow_sensitive"] = False

    conn = get_connection()
    try:
        conn.execute(
            """UPDATE client_profiles
               SET label = ?, companion_type = ?, platform = ?,
                   allow_commands = ?, allow_desktop = ?, allow_sensitive = ?,
                   allow_runtime_control = ?, blocked = ?, notes = ?
               WHERE client_id = ?""",
            (
                _normalize_text(label) or existing["label"] or client_id,
                _normalize_text(companion_type) or existing["companion_type"] or "companion",
                _normalize_text(platform) or existing["platform"] or "",
                1 if updated_flags["allow_commands"] else 0,
                1 if updated_flags["allow_desktop"] else 0,
                1 if updated_flags["allow_sensitive"] else 0,
                1 if updated_flags["allow_runtime_control"] else 0,
                1 if updated_flags["blocked"] else 0,
                _normalize_text(notes) or existing["notes"],
                client_id,
            ),
        )
        conn.commit()
    except Exception as e:
        logger.error(f"Failed to update client policy for '{client_id}': {e}")
        raise
    finally:
        conn.close()

    try:
        from jarvis.services.events import emit_event

        emit_event(
            "client.policy_updated",
            source=existing["last_source"] if existing else "api_local",
            payload={"client_id": client_id, **updated_flags},
            apply_rules=False,
        )
    except Exception:
        pass

    return get_client_profile(client_id, source=existing["last_source"], client_host=existing["last_host"])


def resolve_client_context(
    client_id: str | None = None,
    source: str = "unknown",
    client_host: str | None = None,
    label: str | None = None,
    companion_type: str | None = None,
    platform: str | None = None,
    auto_register: bool = False,
) -> ClientExecutionContext:
    client_id = _normalize_text(client_id) or None
    normalized_source = _normalize_source(source, client_host=client_host)
    row = None

    if client_id:
        if auto_register:
            register_client(
                client_id,
                source=normalized_source,
                client_host=client_host,
                label=label,
                companion_type=companion_type,
                platform=platform,
            )
        row = _fetch_client_row(client_id)

    defaults = _default_policy_for_source(normalized_source)
    configured_flags = _client_flags_from_row(row, defaults)
    effective_flags = _effective_policy_for_source(configured_flags, normalized_source)
    configured_access_mode = _derive_access_mode(configured_flags)
    effective_access_mode = _derive_access_mode(effective_flags)

    if row:
        label_value = _normalize_text(label) or row["label"] or client_id or "anonymous-client"
        companion_value = _normalize_text(companion_type) or row["companion_type"] or _infer_companion_type(normalized_source)
        platform_value = _normalize_text(platform) or row["platform"] or ""
        last_seen_at = row["last_seen_at"]
        registered_at = row["registered_at"]
    else:
        label_value = _normalize_text(label) or client_id or "anonymous-client"
        companion_value = _normalize_text(companion_type) or _infer_companion_type(normalized_source)
        platform_value = _normalize_text(platform)
        last_seen_at = None
        registered_at = None

    return ClientExecutionContext(
        client_id=client_id,
        label=label_value,
        companion_type=companion_value,
        platform=platform_value,
        source=normalized_source,
        client_host=_normalize_text(client_host) or None,
        network_tier=get_network_tier(client_host),
        registered=bool(row),
        blocked=effective_flags["blocked"],
        configured_access_mode=configured_access_mode,
        effective_access_mode=effective_access_mode,
        allow_commands=effective_flags["allow_commands"],
        allow_desktop=effective_flags["allow_desktop"],
        allow_sensitive=effective_flags["allow_sensitive"],
        allow_runtime_control=effective_flags["allow_runtime_control"],
        last_seen_at=last_seen_at,
        registered_at=registered_at,
    )


def get_client_profile(client_id: str, source: str = "unknown", client_host: str | None = None) -> dict | None:
    client_id = _normalize_text(client_id)
    if not client_id:
        return None
    row = _fetch_client_row(client_id)
    if not row:
        return None
    context = resolve_client_context(client_id=client_id, source=source or row["last_source"], client_host=client_host or row["last_host"])
    payload = context.as_dict()
    payload["notes"] = row["notes"]
    payload["metadata"] = _load_metadata(row["metadata"])
    payload["last_source"] = row["last_source"] or payload["source"]
    payload["last_network_tier"] = row["last_network_tier"] or payload["network_tier"]
    return payload


def get_client_registry_snapshot(limit: int = 8, active_window_hours: int = 24) -> dict:
    limit = max(1, min(int(limit or 8), 50))
    active_window_hours = max(1, min(int(active_window_hours or 24), 168))
    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT client_id, label, companion_type, platform,
                      allow_commands, allow_desktop, allow_sensitive, allow_runtime_control,
                      blocked, notes, metadata, registered_at, last_seen_at,
                      last_source, last_host, last_network_tier
               FROM client_profiles
               ORDER BY datetime(last_seen_at) DESC, client_id ASC
               LIMIT ?""",
            (limit,),
        ).fetchall()
        summary_profiles = conn.execute(
            """SELECT client_id, last_source, last_host
               FROM client_profiles"""
        ).fetchall()

        summary_row = conn.execute(
            """SELECT
                   COUNT(*) as total_clients,
                   SUM(CASE WHEN blocked = 1 THEN 1 ELSE 0 END) as blocked_clients,
                   SUM(CASE WHEN last_network_tier = 'trusted' THEN 1 ELSE 0 END) as trusted_clients,
                   SUM(CASE WHEN last_network_tier = 'local' THEN 1 ELSE 0 END) as local_clients,
                   SUM(CASE WHEN last_seen_at >= datetime('now', ?) THEN 1 ELSE 0 END) as active_clients
               FROM client_profiles""",
            (f"-{active_window_hours} hours",),
        ).fetchone()

        usage_rows = conn.execute(
            """SELECT
                   client_id,
                   COUNT(*) as command_count,
                   SUM(CASE WHEN timestamp >= datetime('now', ?) THEN 1 ELSE 0 END) as recent_command_count,
                   SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as success_count,
                   MAX(timestamp) as last_command_at
               FROM activity_log
               WHERE client_id IS NOT NULL AND TRIM(client_id) != ''
               GROUP BY client_id""",
            (f"-{active_window_hours} hours",),
        ).fetchall()
    finally:
        conn.close()

    usage_map = {
        row["client_id"]: {
            "command_count": int(row["command_count"] or 0),
            "recent_command_count": int(row["recent_command_count"] or 0),
            "success_rate": round(
                (int(row["success_count"] or 0) / int(row["command_count"] or 1)) * 100,
                1,
            ) if int(row["command_count"] or 0) else 0.0,
            "last_command_at": row["last_command_at"],
        }
        for row in usage_rows
    }

    items = []
    for row in rows:
        context = resolve_client_context(
            client_id=row["client_id"],
            source=row["last_source"],
            client_host=row["last_host"],
            auto_register=False,
        )
        usage = usage_map.get(row["client_id"], {})
        payload = context.as_dict()
        payload.update(
            {
                "notes": row["notes"],
                "metadata": _load_metadata(row["metadata"]),
                "last_source": row["last_source"] or context.source,
                "last_network_tier": row["last_network_tier"] or context.network_tier,
                "command_count": int(usage.get("command_count", 0)),
                "recent_command_count": int(usage.get("recent_command_count", 0)),
                "success_rate": float(usage.get("success_rate", 0.0)),
                "last_command_at": usage.get("last_command_at"),
            }
        )
        items.append(payload)

    all_contexts = [
        resolve_client_context(
            client_id=row["client_id"],
            source=row["last_source"],
            client_host=row["last_host"],
            auto_register=False,
        )
        for row in summary_profiles
    ]
    control_clients = sum(1 for item in all_contexts if item.effective_access_mode == "control")
    assist_clients = sum(1 for item in all_contexts if item.effective_access_mode == "assist")

    return {
        "summary": {
            "window_hours": active_window_hours,
            "total_clients": int(summary_row["total_clients"] or 0) if summary_row else 0,
            "active_clients": int(summary_row["active_clients"] or 0) if summary_row else 0,
            "blocked_clients": int(summary_row["blocked_clients"] or 0) if summary_row else 0,
            "trusted_clients": int(summary_row["trusted_clients"] or 0) if summary_row else 0,
            "local_clients": int(summary_row["local_clients"] or 0) if summary_row else 0,
            "control_clients": control_clients,
            "assist_clients": assist_clients,
        },
        "clients": items,
    }


