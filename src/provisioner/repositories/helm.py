from typing import Any

from ..config import Config
from .common import proxy_payload


def build_payload(config: Config) -> dict[str, Any]:
    return proxy_payload(config, "HELM")


def required_keys() -> tuple[str, ...]:
    return ("NEXUS_PASSWORD", "HELM_REPOSITORY_NAME", "HELM_REMOTE_URL")
