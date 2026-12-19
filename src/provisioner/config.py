from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, Mapping


DEFAULTS: Mapping[str, str] = {
    "NEXUS_URL": "http://localhost:8081",
    "NEXUS_USERNAME": "admin",
    "NEXUS_VERIFY_SSL": "true",
    "NEXUS_TIMEOUT_SECONDS": "60",
    "NEXUS_UPDATE_EXISTING": "false",
    "NEXUS_BLOB_STORE": "default",
    "NEXUS_STRICT_CONTENT_TYPE_VALIDATION": "true",
    "NEXUS_CONTENT_MAX_AGE": "1440",
    "NEXUS_METADATA_MAX_AGE": "1440",
    "NEXUS_NEGATIVE_CACHE_ENABLED": "true",
    "NEXUS_NEGATIVE_CACHE_TTL": "1440",
    "NEXUS_HTTP_BLOCKED": "false",
    "NEXUS_HTTP_AUTO_BLOCK": "true",
    "NEXUS_HTTP_RETRIES": "0",
    "NEXUS_HTTP_TIMEOUT": "60",
    "NEXUS_HTTP_USER_AGENT_SUFFIX": "",
    "NEXUS_HTTP_ENABLE_CIRCULAR_REDIRECTS": "false",
    "NEXUS_HTTP_ENABLE_COOKIES": "false",
    "NEXUS_HTTP_USE_TRUST_STORE": "false",
    "DOCKER_REPOSITORY_NAME": "docker-proxy",
    "DOCKER_REMOTE_URL": "https://registry-1.docker.io",
    "DOCKER_HTTP_PORT": "8082",
    "DOCKER_HTTPS_PORT": "",
    "DOCKER_V1_ENABLED": "false",
    "DOCKER_INDEX_TYPE": "HUB",
    "DOCKER_INDEX_URL": "",
    "DOCKER_PRESERVE_ENCODED_CHARACTERS": "false",
    "DOCKER_HTTP_AUTH_TYPE": "",
    "DOCKER_HTTP_USERNAME": "",
    "DOCKER_HTTP_PASSWORD": "",
    "DOCKER_HTTP_PREEMPTIVE": "false",
    "PYPI_REPOSITORY_NAME": "pypi-proxy",
    "PYPI_REMOTE_URL": "https://pypi.org/",
    "NPM_REPOSITORY_NAME": "npm-proxy",
    "NPM_REMOTE_URL": "https://registry.npmjs.org/",
    "HELM_REPOSITORY_NAME": "helm-proxy",
    "HELM_REMOTE_URL": "https://charts.helm.sh/stable",
    "UBUNTU_REPOSITORY_NAME": "ubuntu-proxy",
    "UBUNTU_REMOTE_URL": "http://archive.ubuntu.com/ubuntu/",
    "UBUNTU_DISTRIBUTION": "jammy",
    "UBUNTU_ENFORCE_DISTRIBUTION": "false",
    "UBUNTU_FLAT": "false",
    "DEBIAN_REPOSITORY_NAME": "debian-proxy",
    "DEBIAN_REMOTE_URL": "http://deb.debian.org/debian/",
    "DEBIAN_DISTRIBUTION": "stable",
    "DEBIAN_ENFORCE_DISTRIBUTION": "false",
    "DEBIAN_FLAT": "false",
}


def load_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


class Config:
    def __init__(self, env_file: Path | None = None) -> None:
        file_values = load_env_file(env_file or Path.cwd() / ".env")
        self.values = {**DEFAULTS, **file_values}
        self.values.update({key: value for key, value in os.environ.items()})

    def get(self, key: str, default: str | None = None) -> str:
        value = self.values.get(key)
        if value is None or value == "":
            return default or ""
        return value

    def require(self, keys: Iterable[str]) -> None:
        missing = list(dict.fromkeys(key for key in keys if not self.get(key)))
        if missing:
            raise ValueError("Missing required configuration: " + ", ".join(missing))

    def boolean(self, key: str) -> bool:
        value = self.get(key).lower()
        if value not in {"true", "false", "1", "0", "yes", "no"}:
            raise ValueError(f"{key} must be true or false")
        return value in {"true", "1", "yes"}

    def integer(self, key: str) -> int:
        try:
            return int(self.get(key))
        except ValueError as exc:
            raise ValueError(f"{key} must be an integer") from exc
