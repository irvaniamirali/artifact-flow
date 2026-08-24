# Caddy

## Purpose

Caddy provides the public local endpoint:

```text
https://docker.localhost
```

It hides the Nexus Docker connector port from Docker clients.

Without Caddy:

```text
localhost:8082
```

With Caddy:

```text
docker.localhost
```

## Configuration

The Caddy configuration is intentionally minimal:

```caddyfile
docker.localhost {
    tls internal

    reverse_proxy nexus:8082
}
```

## Network

Caddy and Nexus share a dedicated Docker network.

Caddy connects to Nexus using the container name:

```text
nexus:8082
```

The host does not need direct access to Nexus port 8082.

## HTTPS

The configuration uses:

```caddyfile
tls internal
```

Caddy generates a local certificate authority and uses it to issue a certificate for:

```text
docker.localhost
```

This allows the registry endpoint to use HTTPS without requiring a public domain.

## Why HTTPS?

Docker registries are designed to operate over HTTPS.

Using HTTPS also avoids building the project around Docker's insecure-registry configuration.

## Ports

Caddy exposes:

```text
80
443
```

Nexus exposes only:

```text
8081
```

for the administration UI.

The Docker connector:

```text
8082
```

is kept inside the Docker network.

## Final Request Flow

```text
https://docker.localhost
        │
        ▼
      Caddy
        │
        ▼
    nexus:8082
        │
        ▼
   docker-proxy
        │
        ▼
    Docker Hub
```
