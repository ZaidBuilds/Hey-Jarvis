"""
Minimal MCP-style server registry and resource access.
"""

from __future__ import annotations

import json
import os
from jarvis.services.paths import get_jarvis_user_home


_MCP_PATH = os.path.join(get_jarvis_user_home(), "mcp_servers.json")


def _load() -> dict:
    try:
        with open(_MCP_PATH, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"servers": []}


def _save(payload: dict) -> None:
    os.makedirs(os.path.dirname(_MCP_PATH), exist_ok=True)
    with open(_MCP_PATH, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=True)


def list_servers() -> dict:
    payload = _load()
    servers = payload.get("servers") if isinstance(payload, dict) else []
    return {"summary": {"server_count": len(servers)}, "servers": servers}


def register_server(name: str, url: str, resources=None) -> dict:
    payload = _load()
    server = {
        "name": str(name or "").strip(),
        "url": str(url or "").strip(),
        "resources": list(resources or []),
        "authenticated": False,
        "token": None,
    }
    payload["servers"] = [item for item in payload.get("servers", []) if item.get("name") != server["name"]]
    payload["servers"].append(server)
    _save(payload)
    return server


def authenticate_server(name: str, token: str) -> dict | None:
    payload = _load()
    for item in payload.get("servers", []):
        if item.get("name") == str(name or "").strip():
            item["authenticated"] = True
            item["token"] = str(token or "").strip() or None
            _save(payload)
            return item
    return None


def list_resources(server_name: str | None = None) -> dict:
    payload = _load()
    resources = []
    for server in payload.get("servers", []):
        if server_name and server.get("name") != server_name:
            continue
        for item in server.get("resources", []):
            resources.append({"server": server.get("name"), **dict(item)})
    return {"summary": {"resource_count": len(resources)}, "resources": resources}


def read_resource(server_name: str, resource_name: str) -> dict | None:
    payload = _load()
    for server in payload.get("servers", []):
        if server.get("name") != str(server_name or "").strip():
            continue
        for item in server.get("resources", []):
            if item.get("name") == str(resource_name or "").strip():
                return {"server": server.get("name"), "resource": dict(item)}
    return None

