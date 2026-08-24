# Docker Proxy

## Repository

Create a repository using:

```text
Repositories
→ Create repository
→ docker (proxy)
```

Use:

```text
Name:
docker-proxy
```

## Remote Storage

The upstream Docker registry is:

```text
https://registry-1.docker.io
```

This is the registry endpoint used by Nexus to proxy Docker Hub.

## Docker Connector

Configure the Docker connector to listen on:

```text
8082
```

In the final architecture, this port is not exposed directly to the host.

Caddy connects to it through the Docker network.

## Authentication

Docker authentication against the Nexus Docker repository can be tested with:

```bash
docker login localhost:8082
```

Example:

```text
Username: admin
Password: ********

Login Succeeded
```

## Testing the Repository

Test the registry endpoint:

```bash
curl -i http://localhost:8082/v2/
```

An authenticated request should reach Nexus successfully.

A successful Docker pull can be tested with:

```bash
docker pull localhost:8082/alpine:latest
```

## Cache Behavior

The first pull downloads the image from Docker Hub:

```text
Docker
  ↓
Nexus
  ↓
Docker Hub
```

Nexus stores the image in its local cache.

A subsequent pull can then be served from the cache:

```text
Docker
  ↓
Nexus
  ↓
Cache
```

## Verified Example

The following pull successfully passed through Nexus:

```bash
docker pull localhost:8082/alpine:latest
```

The image was downloaded and returned with a content digest.

This confirmed that the Docker proxy was functioning correctly.
