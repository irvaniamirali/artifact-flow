from __future__ import annotations

from typing import Any

from ..config import Config


def proxy_payload(config: Config, prefix: str) -> dict[str, Any]:
    blob_store = config.get(f"{prefix}_BLOB_STORE", config.get("NEXUS_BLOB_STORE", "default"))
    payload: dict[str, Any] = {
        "name": config.get(f"{prefix}_REPOSITORY_NAME"),
        "online": True,
        "storage": {
            "blobStoreName": blob_store,
            "strictContentTypeValidation": config.boolean("NEXUS_STRICT_CONTENT_TYPE_VALIDATION"),
        },
        "cleanup": {"policyNames": []},
        "proxy": {
            "remoteUrl": config.get(f"{prefix}_REMOTE_URL"),
            "contentMaxAge": config.integer("NEXUS_CONTENT_MAX_AGE"),
            "metadataMaxAge": config.integer("NEXUS_METADATA_MAX_AGE"),
        },
        "negativeCache": {
            "enabled": config.boolean("NEXUS_NEGATIVE_CACHE_ENABLED"),
            "timeToLive": config.integer("NEXUS_NEGATIVE_CACHE_TTL"),
        },
        "httpClient": {
            "blocked": config.boolean("NEXUS_HTTP_BLOCKED"),
            "autoBlock": config.boolean("NEXUS_HTTP_AUTO_BLOCK"),
            "connection": {
                "retries": config.integer("NEXUS_HTTP_RETRIES"),
                "userAgentSuffix": config.get("NEXUS_HTTP_USER_AGENT_SUFFIX", ""),
                "timeout": config.integer("NEXUS_HTTP_TIMEOUT"),
                "enableCircularRedirects": config.boolean("NEXUS_HTTP_ENABLE_CIRCULAR_REDIRECTS"),
                "enableCookies": config.boolean("NEXUS_HTTP_ENABLE_COOKIES"),
                "useTrustStore": config.boolean("NEXUS_HTTP_USE_TRUST_STORE"),
            },
        },
    }
    return payload
