# Nexus Repository

## Image

The project uses:

```text
sonatype/nexus3:3.95.2-alpine
```

The Alpine variant keeps the container smaller while supporting the target platform.

## Container

Nexus runs as:

```text
nexus
```

Its administration interface is exposed on:

```text
localhost:8081
```

The Docker Hub repository connector uses:

```text
8082 (default)
```

The port is configurable as `DOCKER_HTTP_PORT`; Caddy forwards requests to the configured value. Additional Docker proxies use `KUBERNETES_HTTP_PORT`, `GHCR_HTTP_PORT`, `GCR_HTTP_PORT`, and `QUAY_HTTP_PORT` (defaults 8083-8086). These connectors are not exposed on the host by the default Compose configuration.

## Persistent Storage

Nexus uses:

```text
/nexus-data
```

inside the container.

This directory is backed by the Docker volume:

```text
nexus-data
```

Persistent storage is required because Nexus stores both repository configuration and cached Docker artifacts there.

## Initial Configuration

After the first startup:

1. Open the Nexus UI.
2. Complete the onboarding process.
3. Accept the End User License Agreement.
4. Configure the administrator account.
5. Copy `.env.example` to `.env`, configure Nexus credentials, and run the relevant repository provisioning script.

The scripts create only their selected repository. Alternatively, repositories can be created through the Nexus UI; see the [repository guides](repositories/README.md) for the corresponding format and client details.

## EULA Requirement

Nexus Community Edition requires the End User License Agreement to be accepted before repository endpoints can be used.

Before accepting the EULA, requests to the Docker Registry endpoint returned:

```text
HTTP/1.1 403 Forbidden
```

with a message indicating that the EULA had not yet been accepted.

This is expected behavior during initial setup.

## Repository Status

Nexus may temporarily report a proxy repository as:

```text
AUTO_BLOCKED_UNAVAILABLE
```

when the upstream registry cannot be reached.

After connectivity is restored, the repository can transition back to:

```text
AVAILABLE
```

The repository status should be checked before troubleshooting Docker client errors.

## Anonymous Docker Pull Prerequisites

Docker repository provisioning enables anonymous pulls separately for each managed Docker repository. This does not change Nexus-wide security settings. For anonymous Docker pulls, also enable Global Anonymous Access, activate the Docker Bearer Token Realm, and grant the configured anonymous user a read privilege for the Docker repository. The provisioner reports missing or unverifiable prerequisites but never modifies global settings.
