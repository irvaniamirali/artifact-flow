# Caddy

## Purpose

Caddy provides HTTPS service endpoints under the configurable `BASE_DOMAIN`, which defaults to `artifact.local`:

| Service | Default hostname | Nexus destination |
|---|---|---|
| Docker Hub | `docker.artifact.local` | Docker connector, port 8082 |
| Kubernetes registry | `k8s.artifact.local` | Docker connector, port 8083 |
| GitHub Container Registry | `ghcr.artifact.local` | Docker connector, port 8084 |
| Google Container Registry | `gcr.artifact.local` | Docker connector, port 8085 |
| Quay | `quay.artifact.local` | Docker connector, port 8086 |
| npm | `npm.artifact.local` | Nexus HTTP port 8081, `NPM_REPOSITORY_NAME` path |
| PyPI | `pypi.artifact.local` | Nexus HTTP port 8081, `PYPI_REPOSITORY_NAME` path |

No separate web dashboard is implemented, so Caddy does not configure a `console` endpoint.

## Configuration and Routing

Caddyfile uses the `{$BASE_DOMAIN}` environment substitution, supplied by Compose. A shared snippet avoids duplicating the TLS and Docker proxy configuration:

```caddyfile
(docker_registry) {
    tls internal
    reverse_proxy {args[0]}
}

docker.{$BASE_DOMAIN} {
    import docker_registry nexus:{env.DOCKER_HTTP_PORT}
}

k8s.{$BASE_DOMAIN} {
    import docker_registry nexus:{env.KUBERNETES_HTTP_PORT}
}
```

The GHCR, GCR, and Quay sites use the same snippet with their corresponding `*_HTTP_PORT` environment variable. Docker connectors default to ports 8082-8086 and remain internal to the Compose network.

npm and PyPI share Nexus's HTTP listener but are restricted to their respective configured repository paths:

```caddyfile
npm.{$BASE_DOMAIN} {
    tls internal
    @npm path /repository/{$NPM_REPOSITORY_NAME} /repository/{$NPM_REPOSITORY_NAME}/*
    handle @npm {
        reverse_proxy nexus:8081
    }
    respond "Not Found" 404
}

pypi.{$BASE_DOMAIN} {
    tls internal
    @pypi path /repository/{$PYPI_REPOSITORY_NAME} /repository/{$PYPI_REPOSITORY_NAME}/*
    handle @pypi {
        reverse_proxy nexus:8081
    }
    respond "Not Found" 404
}
```

Compose passes `BASE_DOMAIN`, all Docker connector ports, and the NPM/PyPI repository names to Caddy. Change `BASE_DOMAIN` in `.env` or the process environment; Caddy hostnames and the local hosts-file setup then use that value without editing the Caddyfile. Package clients include their Nexus repository path in the URL; Caddy only proxies the configured NPM/PyPI repository paths and returns 404 for other paths on those hosts.

## Network and TLS

Caddy and Nexus share a dedicated Docker network. Caddy publishes ports 80 and 443; Nexus publishes only its administration/API port 8081. The Docker connector ports are not published on the host.

Each site uses `tls internal`. Caddy issues local certificates for the configured hostnames. Run `./scripts/setup-local.sh` to map the service hostnames to `127.0.0.1`, and trust Caddy's local root CA in the Docker/package client host as described in [Docker client setup](06-docker-client.md#trusting-the-local-caddy-ca). After changing `BASE_DOMAIN`, rerun the host setup and recreate Caddy so it loads the new hostnames and certificates.
