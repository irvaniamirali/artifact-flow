from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode, urlsplit

from .client import NexusClient, NexusError
from .config import Config
from .repositories import REPOSITORIES
from .repositories import apt
from .repositories import docker


FORMAT_TYPES = {
    "docker": ("docker", "proxy"),
    "kubernetes": ("docker", "proxy"),
    "ghcr": ("docker", "proxy"),
    "gcr": ("docker", "proxy"),
    "quay": ("docker", "proxy"),
    "pypi": ("pypi", "proxy"),
    "npm": ("npm", "proxy"),
    "helm": ("helm", "proxy"),
    "ubuntu": ("apt", "proxy"),
    "debian": ("apt", "proxy"),
}
DOCKER_ECOSYSTEMS = {"docker", "kubernetes", "ghcr", "gcr", "quay"}
BASE_DOMAIN_PATTERN = re.compile(
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*"
)


def normalize(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: normalize(item) for key, item in value.items() if key not in {"password", "routingRuleName", "replication", "firewall"}}
    if isinstance(value, list):
        return sorted((normalize(item) for item in value), key=str)
    if value is None:
        return None
    return value


def find_drift(existing: dict[str, Any], desired: dict[str, Any]) -> list[str]:
    existing_normalized = normalize(existing)
    desired_normalized = normalize(desired)
    drift: list[str] = []
    for key, desired_value in desired_normalized.items():
        existing_value = existing_normalized.get(key)
        if isinstance(desired_value, dict) and isinstance(existing_value, dict):
            for nested_key, nested_desired in desired_value.items():
                if nested_desired != existing_value.get(nested_key):
                    drift.append(key)
                    break
        elif desired_value != existing_value:
            drift.append(key)
    return drift


def build_payload(ecosystem: str, config: Config) -> dict[str, Any]:
    if ecosystem in DOCKER_ECOSYSTEMS:
        return docker.build_payload(config, ecosystem.upper())
    if ecosystem in {"pypi", "npm", "helm"}:
        return REPOSITORIES[ecosystem].build_payload(config)
    return apt.build_payload(config, ecosystem)


def resolve_schema(schema: dict[str, Any], components: dict[str, Any]) -> dict[str, Any]:
    while "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        if name not in components:
            return {}
        schema = components[name]
    return schema


def docker_proxy_request_schema(client: NexusClient) -> tuple[dict[str, Any], dict[str, Any]]:
    try:
        spec = client.request("GET", "/service/rest/swagger.json")
    except NexusError as exc:
        raise NexusError(
            "Could not read Nexus Swagger to verify Docker anonymous-pull support. "
            "Check API access and the target Nexus version."
        ) from exc

    components = spec.get("components", {}).get("schemas", {}) if isinstance(spec, dict) else {}
    path = "/v1/repositories/docker/proxy/{repositoryName}"
    operations = spec.get("paths", {}).get(path, {}) if isinstance(spec, dict) else {}
    put = operations.get("put")
    get = operations.get("get")
    request_schema_ref = (
        put.get("requestBody", {})
        .get("content", {})
        .get("application/json", {})
        .get("schema", {})
    ) if put else {}
    request_schema = resolve_schema(request_schema_ref, components) if request_schema_ref else {}
    docker_schema_ref = request_schema.get("properties", {}).get("docker", {})
    docker_schema = resolve_schema(docker_schema_ref, components) if docker_schema_ref else {}
    response_schema_ref = (
        get.get("responses", {})
        .get("200", {})
        .get("content", {})
        .get("application/json", {})
        .get("schema", {})
    ) if get else {}
    response_schema = resolve_schema(response_schema_ref, components) if response_schema_ref else {}
    response_docker_ref = response_schema.get("properties", {}).get("docker", {})
    response_docker_schema = resolve_schema(response_docker_ref, components) if response_docker_ref else {}
    request_property = docker_schema.get("properties", {}).get("forceBasicAuth", {})
    response_property = response_docker_schema.get("properties", {}).get("forceBasicAuth", {})
    if (
        not get
        or not put
        or request_property.get("type") != "boolean"
        or response_property.get("type") != "boolean"
    ):
        version = spec.get("info", {}).get("version", "unknown") if isinstance(spec, dict) else "unknown"
        raise NexusError(
            f"Nexus {version} Docker proxy GET/PUT API does not expose the boolean "
            f"docker.forceBasicAuth property on {path}; anonymous Docker pulls cannot be safely provisioned or verified."
        )
    return request_schema, components


def project_to_schema(value: Any, schema: dict[str, Any], components: dict[str, Any]) -> Any:
    schema = resolve_schema(schema, components)
    if value is None:
        return None
    if schema.get("type") == "object":
        properties = schema.get("properties", {})
        return {
            key: projected
            for key, property_schema in properties.items()
            if key in value and value[key] is not None
            for projected in [project_to_schema(value[key], property_schema, components)]
        }
    if schema.get("type") == "array":
        item_schema = schema.get("items", {})
        return [project_to_schema(item, item_schema, components) for item in value]
    return value


def validate_required_fields(value: dict[str, Any], schema: dict[str, Any], components: dict[str, Any], path: str = "repository") -> None:
    schema = resolve_schema(schema, components)
    missing = [key for key in schema.get("required", []) if key not in value]
    if missing:
        raise NexusError(
            f"Nexus GET response is missing required writable field(s) {', '.join(missing)} "
            f"at {path}; refusing to update so existing repository settings are not lost."
        )
    for key, property_schema in schema.get("properties", {}).items():
        if key in value and value[key] is not None and isinstance(value[key], dict):
            validate_required_fields(value[key], property_schema, components, f"{path}.{key}")


def docker_update_payload(
    existing: dict[str, Any],
    request_schema: dict[str, Any],
    components: dict[str, Any],
) -> dict[str, Any]:
    payload = project_to_schema(existing, request_schema, components)
    validate_required_fields(payload, request_schema, components)
    docker_settings = payload.get("docker")
    if not isinstance(docker_settings, dict) or "forceBasicAuth" not in docker_settings:
        raise NexusError(
            "Nexus GET response does not expose docker.forceBasicAuth; "
            "cannot safely enable or verify repository-level anonymous pulls."
        )
    docker_settings["forceBasicAuth"] = False
    return payload


def verify_anonymous_docker_pulls(repository: Any, name: str) -> None:
    if not isinstance(repository, dict):
        raise NexusError(
            f"Could not read Docker proxy repository '{name}' after provisioning; "
            "anonymous-pull configuration was not verified."
        )
    docker_settings = repository.get("docker")
    if not isinstance(docker_settings, dict) or not isinstance(docker_settings.get("forceBasicAuth"), bool):
        raise NexusError(
            f"Nexus GET response for '{name}' does not expose docker.forceBasicAuth. "
            "This Nexus API version cannot verify repository-level anonymous pulls."
        )
    if docker_settings["forceBasicAuth"]:
        raise NexusError(
            f"Nexus reports docker.forceBasicAuth=true for '{name}' after provisioning. "
            "Anonymous Docker pulls are not enabled."
        )


def ensure_anonymous_docker_pulls(
    client: NexusClient,
    name: str,
    existing: dict[str, Any],
    request_schema: dict[str, Any],
    components: dict[str, Any],
) -> bool:
    if existing.get("format") != "docker" or existing.get("type") != "proxy":
        raise NexusError(
            f"Repository '{name}' is not a Docker proxy according to its detail response; "
            "refusing to alter it."
        )
    docker_settings = existing.get("docker")
    if not isinstance(docker_settings, dict) or not isinstance(docker_settings.get("forceBasicAuth"), bool):
        raise NexusError(
            f"Nexus GET response for '{name}' does not expose docker.forceBasicAuth. "
            "This Nexus API version cannot safely configure repository-level anonymous pulls."
        )
    if not docker_settings["forceBasicAuth"]:
        return False

    payload = docker_update_payload(existing, request_schema, components)
    path = f"/service/rest/v1/repositories/docker/proxy/{quote(name, safe='')}"
    try:
        client.request("PUT", path, payload)
    except NexusError as exc:
        raise NexusError(
            f"Could not enable anonymous Docker pulls for '{name}' using docker.forceBasicAuth=false. "
            f"Verify repository update permissions and Nexus API compatibility. Details: {exc}"
        ) from exc
    try:
        updated = client.request("GET", path)
    except NexusError as exc:
        raise NexusError(
            f"Nexus accepted the update for '{name}', but the result could not be verified with GET {path}. "
            f"Check the repository manually before relying on anonymous pulls. Details: {exc}"
        ) from exc
    verify_anonymous_docker_pulls(updated, name)
    return True


def report_docker_anonymous_prerequisites(client: NexusClient, repository_name: str) -> None:
    warnings: list[str] = []
    anonymous_settings: dict[str, Any] | None = None
    try:
        result = client.request("GET", "/service/rest/v1/security/anonymous")
        anonymous_settings = result if isinstance(result, dict) else None
        if not anonymous_settings or anonymous_settings.get("enabled") is not True:
            warnings.append("Global Anonymous Access is disabled or could not be confirmed.")
    except NexusError as exc:
        warnings.append(f"Could not verify Global Anonymous Access: {exc}")

    try:
        realms = client.request("GET", "/service/rest/v1/security/realms/active")
        if not isinstance(realms, list) or "DockerToken" not in realms:
            warnings.append("Docker Bearer Token Realm (DockerToken) is not active.")
    except NexusError as exc:
        warnings.append(f"Could not verify active realms: {exc}")

    if anonymous_settings and anonymous_settings.get("enabled") is True:
        user_id = anonymous_settings.get("userId")
        try:
            query = urlencode({"userId": user_id, "source": "default"})
            users = client.request("GET", f"/service/rest/v1/security/users?{query}")
            anonymous_user = next(
                (user for user in users or [] if isinstance(user, dict) and user.get("userId") == user_id),
                None,
            )
            if not anonymous_user or anonymous_user.get("status") != "active":
                warnings.append(f"Could not confirm active anonymous user '{user_id}' or its read permissions.")
            else:
                pending = list(anonymous_user.get("roles") or []) + list(anonymous_user.get("externalRoles") or [])
                privileges: set[str] = set()
                visited: set[str] = set()
                while pending:
                    role_id = pending.pop()
                    if role_id in visited:
                        continue
                    visited.add(role_id)
                    role = client.request(
                        "GET",
                        f"/service/rest/v1/security/roles/{quote(role_id, safe='')}",
                    )
                    if isinstance(role, dict):
                        privileges.update(role.get("privileges") or [])
                        pending.extend(role.get("roles") or [])
                required_reads = {
                    "nx-repository-view-*-*-read",
                    "nx-repository-view-docker-*-read",
                    f"nx-repository-view-docker-{repository_name}-read",
                }
                if not privileges.intersection(required_reads):
                    warnings.append(
                        f"Anonymous user '{user_id}' has no verified read privilege for Docker repository "
                        f"'{repository_name}'. Grant the appropriate nx-repository-view read permission."
                    )
        except NexusError as exc:
            warnings.append(f"Could not verify anonymous-user Docker read permissions: {exc}")

    if warnings:
        print(
            "WARNING: Repository-level anonymous Docker pulls are enabled, but global prerequisites "
            "are incomplete or could not be verified:\n- " + "\n- ".join(warnings),
            file=sys.stderr,
        )
    else:
        print("Verified Global Anonymous Access, Docker Bearer Token Realm, and anonymous Docker read permission.")


def repository_payload_name(ecosystem: str, config: Config) -> str:
    return config.get(f"{ecosystem.upper()}_REPOSITORY_NAME")


def validate_configuration(env_file: Path | None = None) -> int:
    config = Config(env_file)
    if not BASE_DOMAIN_PATTERN.fullmatch(config.get("BASE_DOMAIN")):
        raise ValueError("BASE_DOMAIN must be a DNS hostname without a scheme, port, or trailing dot")
    for key in ("NPM_REPOSITORY_NAME", "PYPI_REPOSITORY_NAME"):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", config.get(key)):
            raise ValueError(f"{key} must contain only letters, numbers, dots, underscores, and hyphens")
    required = ["NEXUS_URL", "NEXUS_USERNAME", "NEXUS_PASSWORD"]
    for ecosystem in FORMAT_TYPES:
        if ecosystem in {"ubuntu", "debian"}:
            required.extend(apt.required_keys(ecosystem))
        elif ecosystem in DOCKER_ECOSYSTEMS:
            required.extend(docker.required_keys(ecosystem.upper()))
        else:
            required.extend(REPOSITORIES[ecosystem].required_keys())
    config.require(required)

    url_keys = ["NEXUS_URL"] + [
        f"{ecosystem.upper()}_REMOTE_URL" for ecosystem in FORMAT_TYPES
    ]
    for key in url_keys:
        parsed_url = urlsplit(config.get(key))
        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            raise ValueError(f"{key} must be an absolute HTTP or HTTPS URL")

    boolean_keys = (
        "NEXUS_VERIFY_SSL",
        "NEXUS_UPDATE_EXISTING",
        "NEXUS_STRICT_CONTENT_TYPE_VALIDATION",
        "NEXUS_NEGATIVE_CACHE_ENABLED",
        "NEXUS_HTTP_BLOCKED",
        "NEXUS_HTTP_AUTO_BLOCK",
        "NEXUS_HTTP_ENABLE_CIRCULAR_REDIRECTS",
        "NEXUS_HTTP_ENABLE_COOKIES",
        "NEXUS_HTTP_USE_TRUST_STORE",
        "UBUNTU_ENFORCE_DISTRIBUTION",
        "UBUNTU_FLAT",
        "DEBIAN_ENFORCE_DISTRIBUTION",
        "DEBIAN_FLAT",
    )
    for key in boolean_keys:
        config.boolean(key)
    for ecosystem in FORMAT_TYPES:
        if ecosystem not in DOCKER_ECOSYSTEMS:
            continue
        prefix = ecosystem.upper()
        for suffix in ("V1_ENABLED", "PRESERVE_ENCODED_CHARACTERS", "HTTP_PREEMPTIVE"):
            config.boolean(f"{prefix}_{suffix}")

    integer_keys = (
        "NEXUS_TIMEOUT_SECONDS",
        "NEXUS_CONTENT_MAX_AGE",
        "NEXUS_METADATA_MAX_AGE",
        "NEXUS_NEGATIVE_CACHE_TTL",
        "NEXUS_HTTP_RETRIES",
        "NEXUS_HTTP_TIMEOUT",
    )
    for key in integer_keys:
        config.integer(key)
    if config.integer("NEXUS_TIMEOUT_SECONDS") < 1:
        raise ValueError("NEXUS_TIMEOUT_SECONDS must be at least 1")
    if not 0 <= config.integer("NEXUS_HTTP_RETRIES") <= 10:
        raise ValueError("NEXUS_HTTP_RETRIES must be between 0 and 10")
    if not 1 <= config.integer("NEXUS_HTTP_TIMEOUT") <= 3600:
        raise ValueError("NEXUS_HTTP_TIMEOUT must be between 1 and 3600")
    docker_ports: dict[int, str] = {}
    for ecosystem in FORMAT_TYPES:
        if ecosystem not in DOCKER_ECOSYSTEMS:
            continue
        prefix = ecosystem.upper()
        for suffix in ("HTTP_PORT", "HTTPS_PORT"):
            key = f"{prefix}_{suffix}"
            value = config.get(key)
            if not value:
                continue
            port = config.integer(key)
            if not 1 <= port <= 65535:
                raise ValueError(f"{key} must be between 1 and 65535")
            if port in docker_ports:
                raise ValueError(
                    f"{key} conflicts with {docker_ports[port]}; Docker connector ports must be unique"
                )
            docker_ports[port] = key

    for ecosystem in FORMAT_TYPES:
        build_payload(ecosystem, config)
    print(f"Configuration is valid for all {len(FORMAT_TYPES)} repositories; no Nexus API request was made.")
    return 0


def provision(ecosystem: str, env_file: Path | None = None) -> int:
    if ecosystem not in FORMAT_TYPES:
        raise ValueError(f"Unsupported ecosystem: {ecosystem}")
    config = Config(env_file)
    expected_format, expected_type = FORMAT_TYPES[ecosystem]
    if ecosystem in {"ubuntu", "debian"}:
        ecosystem_required = apt.required_keys(ecosystem)
    elif ecosystem in DOCKER_ECOSYSTEMS:
        ecosystem_required = docker.required_keys(ecosystem.upper())
    else:
        ecosystem_required = REPOSITORIES[ecosystem].required_keys()
    required = ("NEXUS_PASSWORD", "NEXUS_USERNAME", "NEXUS_URL") + ecosystem_required
    config.require(required)

    client = NexusClient(
        config.get("NEXUS_URL"),
        config.get("NEXUS_USERNAME"),
        config.get("NEXUS_PASSWORD"),
        config.boolean("NEXUS_VERIFY_SSL"),
        config.integer("NEXUS_TIMEOUT_SECONDS"),
    )
    docker_schema: tuple[dict[str, Any], dict[str, Any]] | None = None
    if ecosystem in DOCKER_ECOSYSTEMS:
        docker_schema = docker_proxy_request_schema(client)

    name = repository_payload_name(ecosystem, config)
    existing_summary = client.request("GET", f"/service/rest/v1/repositories/{name}")
    desired = build_payload(ecosystem, config)

    if existing_summary is None:
        try:
            client.request("POST", f"/service/rest/v1/repositories/{expected_format}/{expected_type}", desired)
        except NexusError as exc:
            if ecosystem in DOCKER_ECOSYSTEMS:
                raise NexusError(
                    f"Could not create Docker proxy '{name}' with anonymous pulls enabled "
                    f"(docker.forceBasicAuth=false). Verify repository creation permissions and API compatibility. "
                    f"Details: {exc}"
                ) from exc
            raise
        created = client.request("GET", f"/service/rest/v1/repositories/{name}")
        if created is None:
            raise NexusError(f"Repository '{name}' was not found after the create request.")
        if created.get("format") != expected_format or created.get("type") != expected_type:
            raise NexusError(
                f"Repository '{name}' has unexpected format/type after creation: "
                f"{created.get('format')}/{created.get('type')}"
            )
        if ecosystem in DOCKER_ECOSYSTEMS:
            docker_path = f"/service/rest/v1/repositories/docker/proxy/{quote(name, safe='')}"
            docker_created = client.request("GET", docker_path)
            verify_anonymous_docker_pulls(docker_created, name)
            report_docker_anonymous_prerequisites(client, name)
        print(f"Created {ecosystem} proxy repository '{name}'.")
        print(f"Format={expected_format} type={expected_type}")
        print(f"Remote URL={desired['proxy']['remoteUrl']}")
        print(f"Blob store={desired['storage']['blobStoreName']}")
        return 0

    if existing_summary.get("format") != expected_format or existing_summary.get("type") != expected_type:
        raise NexusError(
            f"Repository '{name}' exists as format/type "
            f"{existing_summary.get('format')}/{existing_summary.get('type')}; expected {expected_format}/{expected_type}"
        )

    if ecosystem in DOCKER_ECOSYSTEMS:
        if docker_schema is None:
            raise NexusError("Docker repository API schema was not initialized.")
        docker_path = f"/service/rest/v1/repositories/docker/proxy/{quote(name, safe='')}"
        existing_docker = client.request("GET", docker_path)
        if not isinstance(existing_docker, dict):
            raise NexusError(
                f"Could not read existing Docker proxy configuration for '{name}' from GET {docker_path}; "
                "refusing to update without preserving its settings."
            )
        updated = ensure_anonymous_docker_pulls(
            client,
            name,
            existing_docker,
            docker_schema[0],
            docker_schema[1],
        )
        current_docker = client.request("GET", docker_path)
        if not isinstance(current_docker, dict):
            raise NexusError(
                f"Could not re-read Docker proxy '{name}' after checking anonymous pulls; "
                "repository configuration drift cannot be reported safely."
            )
        if updated:
            print(f"Enabled anonymous Docker pulls for '{name}' and verified the resulting configuration.")
        else:
            print(f"Anonymous Docker pulls are already enabled for '{name}'; no repository update was needed.")
        drift = find_drift(current_docker, desired)
        if drift:
            print(f"Other configuration drift remains in: {', '.join(drift)}")
            if config.boolean("NEXUS_UPDATE_EXISTING"):
                client.request("PUT", docker_path, desired)
                final_docker = client.request("GET", docker_path)
                verify_anonymous_docker_pulls(final_docker, name)
                print(f"Updated '{name}' to match the remaining desired configuration.")
            else:
                print("No other changes were made. Set NEXUS_UPDATE_EXISTING=true to update other settings.")
        report_docker_anonymous_prerequisites(client, name)
        return 0

    existing_detail = client.request(
        "GET",
        f"/service/rest/v1/repositories/{expected_format}/{expected_type}/{name}",
    )
    drift = find_drift(existing_detail or {}, desired)
    if not drift:
        print(f"Repository '{name}' already exists and matches the desired configuration.")
        return 0
    print(f"Repository '{name}' exists but has configuration drift in: {', '.join(drift)}")
    if not config.boolean("NEXUS_UPDATE_EXISTING"):
        print("No changes were made. Set NEXUS_UPDATE_EXISTING=true to update it explicitly.")
        return 0
    client.request(
        "PUT",
        f"/service/rest/v1/repositories/{expected_format}/{expected_type}/{name}",
        desired,
    )
    print(f"Updated repository '{name}' to match the desired configuration.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Provision one Nexus proxy repository.")
    parser.add_argument("ecosystem", nargs="?", choices=sorted(FORMAT_TYPES))
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--validate", action="store_true", help="Validate all configuration without contacting Nexus.")
    args = parser.parse_args(argv)
    try:
        if args.validate:
            if args.ecosystem:
                parser.error("an ecosystem cannot be specified with --validate")
            return validate_configuration(args.env_file)
        if not args.ecosystem:
            parser.error("an ecosystem is required unless --validate is specified")
        return provision(args.ecosystem, args.env_file)
    except (NexusError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
