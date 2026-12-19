from typing import Any

from ..config import Config
from .common import proxy_payload


def build_payload(config: Config, ecosystem: str) -> dict[str, Any]:
    prefix = ecosystem.upper()
    payload = proxy_payload(config, prefix)
    payload["apt"] = {
        "distribution": config.get(f"{prefix}_DISTRIBUTION", ""),
        "flat": config.boolean(f"{prefix}_FLAT"),
        "enforceDistribution": config.boolean(f"{prefix}_ENFORCE_DISTRIBUTION"),
    }
    if config.boolean(f"{prefix}_ENFORCE_DISTRIBUTION") and not payload["apt"]["distribution"]:
        raise ValueError(f"{prefix}_DISTRIBUTION is required when {prefix}_ENFORCE_DISTRIBUTION=true")
    return payload


def required_keys(ecosystem: str) -> tuple[str, ...]:
    prefix = ecosystem.upper()
    return ("NEXUS_PASSWORD", f"{prefix}_REPOSITORY_NAME", f"{prefix}_REMOTE_URL")
