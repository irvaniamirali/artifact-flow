# Docker Client

## Direct Nexus Test

Before introducing Caddy, the Docker client was tested directly against Nexus:

```bash
docker login localhost:8082
```

Then:

```bash
docker pull localhost:8082/alpine:latest
```

This successfully downloaded the image.

## Hostname Test

The final endpoint is:

```text
https://docker.localhost
```

Therefore the expected Docker command becomes:

```bash
docker login docker.localhost
```

and:

```bash
docker pull docker.localhost/alpine:latest
```

No repository port is required in the client-facing command.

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

```text
docker pull alpine
       │
       ▼
Local Docker Mirror
       │
       ▼
Nexus
       │
       ├── Cache Hit → return image
       │
       └── Cache Miss → Docker Hub
```

## Important

The registry should first be tested explicitly using:

```text
docker.localhost
```

before configuring it as a global Docker mirror.

This prevents a broken local registry configuration from affecting all Docker pulls.
