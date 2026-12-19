from __future__ import annotations

from typing import Any

from ..config import Config
from .common import proxy_payload


def build_payload(config: Config) -> dict[str, Any]:
    payload = proxy_payload(config, "DOCKER")
    payload["proxy"]["preserveEncodedCharacters"] = config.boolean("DOCKER_PRESERVE_ENCODED_CHARACTERS")
    payload["docker"] = {
        "v1Enabled": config.boolean("DOCKER_V1_ENABLED"),
        # Nexus exposes anonymous Docker pulls as the inverse of forceBasicAuth.
        "forceBasicAuth": False,
        "httpPort": config.integer("DOCKER_HTTP_PORT"),
    }
    https_port = config.get("DOCKER_HTTPS_PORT")
    if https_port:
        payload["docker"]["httpsPort"] = int(https_port)
    payload["dockerProxy"] = {
        "indexType": config.get("DOCKER_INDEX_TYPE", "HUB").upper(),
    }
    index_url = config.get("DOCKER_INDEX_URL")
    if index_url:
        payload["dockerProxy"]["indexUrl"] = index_url

    auth_type = config.get("DOCKER_HTTP_AUTH_TYPE")
    if auth_type:
        auth_type = auth_type.upper()
        if auth_type != "USERNAME":
            raise ValueError("DOCKER_HTTP_AUTH_TYPE must be USERNAME")
        authentication: dict[str, Any] = {
            "type": "username",
            "preemptive": config.boolean("DOCKER_HTTP_PREEMPTIVE"),
        }
        username = config.get("DOCKER_HTTP_USERNAME")
        password = config.get("DOCKER_HTTP_PASSWORD")
        if not username or not password:
            raise ValueError("DOCKER_HTTP_USERNAME and DOCKER_HTTP_PASSWORD are required when remote authentication is enabled")
        authentication.update({"username": username, "password": password})
        payload["httpClient"]["authentication"] = authentication
    return payload


def required_keys() -> tuple[str, ...]:
    return ("NEXUS_PASSWORD", "DOCKER_REPOSITORY_NAME", "DOCKER_REMOTE_URL")
