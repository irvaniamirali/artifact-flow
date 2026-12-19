# Project Architecture

## Overview

This project runs Sonatype Nexus Repository with Caddy as the public endpoint for Docker Hub, Kubernetes, GHCR, GCR, Quay, npm, and PyPI. All seven Caddy endpoints are service subdomains under the configurable `BASE_DOMAIN`, which defaults to `artifact.local`.

Docker clients connect through a distinct Caddy hostname and Nexus Docker connector to the matching Docker proxy. npm and PyPI clients connect through their Caddy hostname and include the configured Nexus repository path in their URLs; Caddy proxies only those paths. Helm and APT clients continue to access Nexus directly.

```mermaid
flowchart TD
    subgraph LocalHost["Local Host"]
        Client["Docker / package client"] -->|"HTTPS, service subdomain"| Caddy["Caddy"]
        Caddy -->|"Docker connector or Nexus :8081"| Nexus["Nexus"]
        Nexus --> Proxy["Matching proxy repository"]
        Proxy --> LocalCache["Local Cache"]
    end
    Nexus -->|"Cache miss"| Upstream["Docker / npm / PyPI upstream"]
    Upstream -->|"Upstream content"| Nexus
```

## Request Flow

On the first pull:

```mermaid
flowchart TD
    Client["Docker / package client"] --> Caddy["Service-specific Caddy hostname"]
    Caddy --> Nexus["Matching Nexus repository"]
    Nexus --> Upstream["Configured upstream"]
    Upstream --> NexusCache["Nexus Cache"]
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

Docker connector ports are internal:

```text
nexus:8082-8086
```

Registry-specific hostnames hide all connector ports from Docker clients:

```text
https://docker.artifact.local
https://k8s.artifact.local
https://ghcr.artifact.local
https://gcr.artifact.local
https://quay.artifact.local
https://npm.artifact.local
https://pypi.artifact.local
```

Caddy also provides local HTTPS using its internal CA.

The Docker connector is a Nexus repository setting. Caddy is a separate reverse proxy and does not create or configure that connector. Each configured connector port is forwarded by Caddy and remains inside the Docker network. Defaults are 8082 for Docker Hub, and 8083-8086 for Kubernetes, GHCR, GCR, and Quay. npm and PyPI use Nexus port 8081, with Caddy adding their configured repository paths.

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

Repository-specific provisioning and client details are in the [repository documentation index](repositories/README.md). Each Docker proxy has an independent upstream URL, cache, connector, and local hostname; image paths following the hostname are passed through unchanged. npm and PyPI service hostnames route to their configured repository names.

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
