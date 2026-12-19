from typing import Any

from ..config import Config
from .common import proxy_payload


def build_payload(config: Config) -> dict[str, Any]:
    return proxy_payload(config, "NPM")


def required_keys() -> tuple[str, ...]:
    return ("NEXUS_PASSWORD", "NPM_REPOSITORY_NAME", "NPM_REMOTE_URL")
