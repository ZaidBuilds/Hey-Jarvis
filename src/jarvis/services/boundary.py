"""
Shared local API boundary helpers.
"""

from __future__ import annotations

import ipaddress

from jarvis.config import (
    LOCAL_API_HOST,
    LOCAL_API_PORT,
    LOCAL_API_REQUIRE_AUTH,
    LOCAL_API_TOKEN,
    TRUSTED_NETWORKS,
)


def _normalize_host(value: str | None) -> str:
    return str(value or "").strip() or "127.0.0.1"


def _normalize_address(value: str | None) -> str:
    value = str(value or "").strip()
    if value.startswith("[") and value.endswith("]"):
        return value[1:-1]
    return value


def _parse_ip(value: str | None):
    try:
        return ipaddress.ip_address(_normalize_address(value))
    except ValueError:
        return None


def _iter_trusted_networks(trusted_networks=None):
    items = trusted_networks if trusted_networks is not None else TRUSTED_NETWORKS
    for item in items or ():
        raw = str(item or "").strip()
        if not raw:
            continue
        try:
            if "/" in raw:
                yield ipaddress.ip_network(raw, strict=False)
            else:
                ip_value = ipaddress.ip_address(raw)
                width = 32 if ip_value.version == 4 else 128
                yield ipaddress.ip_network(f"{ip_value}/{width}", strict=False)
        except ValueError:
            continue


def is_loopback_host(host: str | None = None) -> bool:
    normalized = _normalize_address(_normalize_host(host or LOCAL_API_HOST)).lower()
    if normalized == "localhost":
        return True
    parsed = _parse_ip(normalized)
    return bool(parsed and parsed.is_loopback)


def is_trusted_client_host(host: str | None, trusted_networks=None) -> bool:
    parsed = _parse_ip(host)
    if parsed is None or parsed.is_loopback:
        return False
    for network in _iter_trusted_networks(trusted_networks=trusted_networks):
        if parsed.version == network.version and parsed in network:
            return True
    return False


def get_network_tier(host: str | None, trusted_networks=None) -> str:
    if is_loopback_host(host):
        return "local"
    if is_trusted_client_host(host, trusted_networks=trusted_networks):
        return "trusted"
    return "remote"


def classify_api_source(client_host: str | None, trusted_networks=None) -> str:
    tier = get_network_tier(client_host, trusted_networks=trusted_networks)
    if tier == "local":
        return "api_local"
    if tier == "trusted":
        return "api_trusted"
    return "api_remote"


def api_auth_required(host: str | None = None, token: str | None = None) -> bool:
    return bool(LOCAL_API_REQUIRE_AUTH or (token if token is not None else LOCAL_API_TOKEN) or not is_loopback_host(host))


def get_api_configuration(host: str | None = None, port: int | None = None, trusted_networks=None) -> dict:
    effective_host = _normalize_host(host or LOCAL_API_HOST)
    effective_port = int(port or LOCAL_API_PORT)
    token = str(LOCAL_API_TOKEN or "").strip()
    loopback_only = is_loopback_host(effective_host)
    auth_required = api_auth_required(effective_host, token)
    trusted = [str(network) for network in _iter_trusted_networks(trusted_networks=trusted_networks)]
    return {
        "host": effective_host,
        "port": effective_port,
        "base_url": f"http://{effective_host}:{effective_port}",
        "loopback_only": loopback_only,
        "remote_clients_enabled": not loopback_only,
        "auth_required": auth_required,
        "token_configured": bool(token),
        "trusted_networks": trusted,
        "trusted_networks_enabled": bool(trusted),
    }


def validate_api_configuration(host: str | None = None, port: int | None = None, trusted_networks=None) -> dict:
    config = get_api_configuration(host=host, port=port, trusted_networks=trusted_networks)
    if config["remote_clients_enabled"] and not config["token_configured"]:
        raise RuntimeError(
            "JARVIS_LOCAL_API_TOKEN must be set before binding the local API to a non-loopback host."
        )
    return config
