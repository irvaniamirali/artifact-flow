from typing import Any

from ..config import Config
from .common import proxy_payload


def build_payload(config: Config) -> dict[str, Any]:
    return proxy_payload(config, "PYPI")


def required_keys() -> tuple[str, ...]:
    return ("NEXUS_PASSWORD", "PYPI_REPOSITORY_NAME", "PYPI_REMOTE_URL")
