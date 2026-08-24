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

The Docker repository connector uses:

```text
8082
```

but this port is only consumed internally by Caddy in the final architecture.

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
5. Create a Docker proxy repository.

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
