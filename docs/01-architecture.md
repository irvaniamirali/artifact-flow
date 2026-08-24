# Architecture

## Overview

This project provides a minimal local Docker registry cache.

Instead of pulling images directly from Docker Hub every time, Docker communicates with a local Nexus Docker proxy repository.

Caddy provides a clean local hostname and HTTPS endpoint.

```text
                         Internet
                            │
                            ▼
                       Docker Hub
                            ▲
                            │
                       Cache Miss
                            │
                            ▼
┌──────────────────────────────────────────────┐
│                  Local Host                  │
│                                              │
│  Docker Client                               │
│       │                                      │
│       │ HTTPS                                │
│       ▼                                      │
│  docker.localhost                            │
│       │                                      │
│       ▼                                      │
│     Caddy                                    │
│       │                                      │
│       │ HTTP                                 │
│       ▼                                      │
│     Nexus                                    │
│       │                                      │
│       ▼                                      │
│  docker-proxy                                │
│       │                                      │
│       ▼                                      │
│  Local Cache                                 │
└──────────────────────────────────────────────┘
```

## Request Flow

On the first pull:

```text
Docker
  │
  ▼
Caddy
  │
  ▼
Nexus
  │
  ▼
Docker Hub
  │
  ▼
Nexus Cache
  │
  ▼
Docker
```

On subsequent pulls:

```text
Docker
  │
  ▼
Caddy
  │
  ▼
Nexus
  │
  ▼
Local Cache
  │
  ▼
Docker
```

## Why Nexus?

Nexus already provides Docker proxy repository functionality, including:

* Remote registry proxying
* Artifact caching
* Persistent storage
* Docker Registry API support
* Repository management

Using Nexus avoids running a separate Docker Registry cache service.

## Why Caddy?

Nexus exposes its Docker connector on an internal port.

Using:

```text
docker.localhost:8082
```

would expose an implementation detail in every Docker command.

Caddy removes the port from the public endpoint:

```text
https://docker.localhost
```

Caddy also provides local HTTPS using its internal CA.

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
