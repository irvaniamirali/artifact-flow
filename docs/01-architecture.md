# Project Architecture

## Overview

This project runs Sonatype Nexus Repository with Caddy as the public Docker endpoint and provides shared automation for Docker, PyPI, npm, Helm, Ubuntu APT, and Debian APT proxy repositories.

For Docker, clients connect through Caddy to the Nexus Docker connector. Nexus proxies upstream registries and caches downloaded artifacts. Other ecosystems connect directly to their respective Nexus repository URLs.

```mermaid
flowchart TD
    subgraph LocalHost["Local Host"]
        DockerClient["Docker Client"] -->|"HTTPS"| DockerHost["docker.local"]
        DockerHost --> Caddy["Caddy"]
        Caddy -->|"HTTP :DOCKER_HTTP_PORT (default 8082)"| Nexus["Nexus"]
        Nexus --> DockerProxy["docker-proxy"]
        DockerProxy --> LocalCache["Local Cache"]
    end
    Nexus -->|"Cache miss"| DockerHub["Docker Hub"]
    DockerHub -->|"Upstream content"| Nexus
```

## Request Flow

On the first pull:

```mermaid
flowchart TD
    Docker["Docker"] --> Caddy["Caddy"]
    Caddy --> Nexus["Nexus"]
    Nexus --> DockerHub["Docker Hub"]
    DockerHub --> NexusCache["Nexus Cache"]
    NexusCache --> Docker
```

On subsequent pulls:

```mermaid
flowchart TD
    Docker["Docker"] --> Caddy["Caddy"]
    Caddy --> Nexus["Nexus"]
    Nexus --> LocalCache["Local Cache"]
    LocalCache --> Docker
```

## Why Nexus?

Nexus provides proxy repositories, artifact caching, persistent storage, registry APIs, and repository management across the supported formats.

## Docker Request Flow and Caddy

Nexus exposes its Docker connector on an internal port.

Using:

```text
docker.local:8082
```

would expose an implementation detail in every Docker command.

Caddy removes the port from the public endpoint:

```text
https://docker.local
```

Caddy also provides local HTTPS using its internal CA.

The Docker connector is a Nexus repository setting. Caddy is a separate reverse proxy and does not create or configure that connector. The configured connector port is forwarded by Caddy and remains inside the Docker network.

## Provisioner Architecture

The ecosystem scripts are thin entry points to a shared Python standard-library provisioner:

```mermaid
flowchart TD
    EntryPoint["scripts/&lt;ecosystem&gt;.sh"] --> Provisioner["src/provisioner/provisioner.py"]
    Provisioner --> Config["src/provisioner/config.py"]
    Config --> Client["src/provisioner/client.py"]
    Client --> Repository["src/provisioner/repositories/&lt;format&gt;.py"]
    Repository --> NexusAPI["Sonatype Nexus REST API"]
```

Each script selects only one ecosystem. The provisioner loads centralized configuration, checks the repository's existing format and type, and compares its configuration with the desired settings. It creates a missing repository, reports drift without changing an existing repository, or updates it only when `NEXUS_UPDATE_EXISTING=true`.

HTTP Basic authentication is used for Nexus API access. Credentials are not included in logs or drift summaries.

Repository-specific provisioning and client details are in the [repository documentation index](repositories/README.md).

## Minimalism

The project intentionally avoids:

* Kubernetes
* Nginx
* Traefik
* PostgreSQL
* External databases
* Additional registry services
* Automatic restart policies

The runtime consists of only two containers:

```text
caddy
nexus
```

## Manual Lifecycle

Neither service has a restart policy.

Start:

```bash
docker compose up -d
```

Stop:

```bash
docker compose down
```

This means starting Docker Desktop does not automatically start the registry cache.
