from __future__ import annotations

from typing import Any

from ..config import Config
from .common import proxy_payload


def build_payload(config: Config, prefix: str = "DOCKER") -> dict[str, Any]:
    payload = proxy_payload(config, prefix)
    payload["proxy"]["preserveEncodedCharacters"] = config.boolean(f"{prefix}_PRESERVE_ENCODED_CHARACTERS")
    payload["docker"] = {
        "v1Enabled": config.boolean(f"{prefix}_V1_ENABLED"),
        # Nexus exposes anonymous Docker pulls as the inverse of forceBasicAuth.
        "forceBasicAuth": False,
        "httpPort": config.integer(f"{prefix}_HTTP_PORT"),
    }
    https_port = config.get(f"{prefix}_HTTPS_PORT")
    if https_port:
        payload["docker"]["httpsPort"] = int(https_port)
    index_type = config.get(f"{prefix}_INDEX_TYPE", "HUB").upper()
    if index_type not in {"HUB", "REGISTRY", "SITE"}:
        raise ValueError(f"{prefix}_INDEX_TYPE must be HUB, REGISTRY, or SITE")
    payload["dockerProxy"] = {
        "indexType": index_type,
    }
    index_url = config.get(f"{prefix}_INDEX_URL")
    if index_url:
        payload["dockerProxy"]["indexUrl"] = index_url

    auth_type = config.get(f"{prefix}_HTTP_AUTH_TYPE")
    if auth_type:
        auth_type = auth_type.upper()
        if auth_type != "USERNAME":
            raise ValueError(f"{prefix}_HTTP_AUTH_TYPE must be USERNAME")
        authentication: dict[str, Any] = {
            "type": "username",
            "preemptive": config.boolean(f"{prefix}_HTTP_PREEMPTIVE"),
        }
        username = config.get(f"{prefix}_HTTP_USERNAME")
        password = config.get(f"{prefix}_HTTP_PASSWORD")
        if not username or not password:
            raise ValueError(
                f"{prefix}_HTTP_USERNAME and {prefix}_HTTP_PASSWORD are required "
                "when remote authentication is enabled"
            )
        authentication.update({"username": username, "password": password})
        payload["httpClient"]["authentication"] = authentication
    return payload


def required_keys(prefix: str = "DOCKER") -> tuple[str, ...]:
    return ("NEXUS_PASSWORD", f"{prefix}_REPOSITORY_NAME", f"{prefix}_REMOTE_URL")
