# Docker Client

## Direct Nexus Test

When the Nexus connector is explicitly exposed on the host for testing, the Docker client can connect directly:

```bash
docker pull localhost:8082/alpine:latest
```

The default Compose file does not publish the connector port on the host; the normal client endpoint is Caddy.

## Hostname Test

The final endpoint is:

```text
https://docker.local
```

Therefore the expected Docker command becomes:

```bash
docker pull docker.local/library/alpine:latest
```

The Docker proxy is provisioned for anonymous pulls, so no Docker username or password is required for pulls. This applies to Docker image pulls only, not every Nexus format or operation.

If Docker already has credentials saved for this registry, remove them before testing the anonymous path:

```bash
docker logout docker.local
docker pull docker.local/library/alpine:latest
```

Logging out is only necessary when credentials were previously stored; it is not a prerequisite for anonymous pulls. `docker login` may still be needed for authenticated operations such as pushing to a repository that requires authentication.

## Local Hostname

The hostname resolves to:

```text
127.0.0.1
```

using `/etc/hosts`.

The helper script:

```bash
./scripts/setup-local.sh
```

configures this entry.

## Docker Mirror

The next stage of the project is configuring Docker Desktop to use the local Nexus endpoint as a registry mirror.

This should only be enabled after the HTTPS endpoint and Docker trust configuration have been verified.

The goal is to allow normal image pulls to transparently use the local cache.

Conceptually:

```mermaid
flowchart TD
    Pull["docker pull alpine"] --> LocalMirror["Local Docker Mirror"]
    LocalMirror --> Nexus["Nexus"]
    Nexus -->|"Cache Hit: return image"| Pull
    Nexus -->|"Cache Miss"| DockerHub["Docker Hub"]
```

## Important

The registry should first be tested explicitly using:

```text
docker.local
```

before configuring it as a global Docker mirror.

This prevents a broken local registry configuration from affecting all Docker pulls.

## Nexus Prerequisites

Repository provisioning enables anonymous pulls for each managed Docker repository. Nexus must also have **Global Anonymous Access** enabled, the **Docker Bearer Token Realm** active, and the anonymous user granted a repository read privilege such as `nx-repository-view-*-*-read`. Provisioning reports these global prerequisites but does not change them.
