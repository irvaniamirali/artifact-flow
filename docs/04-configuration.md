# Configuration

Copy `.env.example` to `.env`. Nexus variables and ecosystem variables are loaded from this file. Process environment variables take precedence over `.env` values.

## Nexus connection

| Variable | Default | Required | Description |
|---|---:|---:|---|
| `NEXUS_URL` | `http://localhost:8081` | Yes | Nexus base URL |
| `NEXUS_USERNAME` | `admin` | Yes | Nexus API username |
| `NEXUS_PASSWORD` | none | Yes | Nexus API password |
| `NEXUS_VERIFY_SSL` | `true` | No | Validate Nexus TLS certificates |
| `NEXUS_TIMEOUT_SECONDS` | `60` | No | HTTP request timeout |
| `NEXUS_UPDATE_EXISTING` | `false` | No | Allow explicit updates for detected drift |

## Shared proxy settings

| Variable | Default | Required | Description |
|---|---:|---:|---|
| `NEXUS_BLOB_STORE` | `default` | No | Default blob store |
| `NEXUS_STRICT_CONTENT_TYPE_VALIDATION` | `true` | No | Validate content MIME types |
| `NEXUS_CONTENT_MAX_AGE` | `1440` | No | Artifact cache recheck interval in minutes |
| `NEXUS_METADATA_MAX_AGE` | `1440` | No | Metadata cache recheck interval in minutes |
| `NEXUS_NEGATIVE_CACHE_ENABLED` | `true` | No | Cache not-found responses |
| `NEXUS_NEGATIVE_CACHE_TTL` | `1440` | No | Negative-cache lifetime in minutes |
| `NEXUS_HTTP_BLOCKED` | `false` | No | Block outbound HTTP connections |
| `NEXUS_HTTP_AUTO_BLOCK` | `true` | No | Automatically block unreachable remotes |
| `NEXUS_HTTP_RETRIES` | `0` | No | Retry count, 0-10 |
| `NEXUS_HTTP_TIMEOUT` | `60` | No | Remote activity timeout, 1-3600 seconds |
| `NEXUS_HTTP_USER_AGENT_SUFFIX` | empty | No | Custom User-Agent suffix |
| `NEXUS_HTTP_ENABLE_CIRCULAR_REDIRECTS` | `false` | No | Allow circular redirects |
| `NEXUS_HTTP_ENABLE_COOKIES` | `false` | No | Enable outbound cookies |
| `NEXUS_HTTP_USE_TRUST_STORE` | `false` | No | Use the Nexus truststore for upstream TLS |

Every ecosystem supports `<PREFIX>_REPOSITORY_NAME`, `<PREFIX>_REMOTE_URL`, and `<PREFIX>_BLOB_STORE`. Docker Hub uses `DOCKER_*`; the Kubernetes, GHCR, GCR, and Quay Docker proxies use `KUBERNETES_*`, `GHCR_*`, `GCR_*`, and `QUAY_*`; other prefixes are PyPI `PYPI_*`, npm `NPM_*`, Helm `HELM_*`, Ubuntu `UBUNTU_*`, and Debian `DEBIAN_*`.

## Local service hostnames

| Variable | Default | Description |
|---|---|---|
| `BASE_DOMAIN` | `artifact.local` | Base domain used to build local Caddy service hostnames |

`BASE_DOMAIN` defaults to `artifact.local`. Caddy composes service hostnames as `docker.<BASE_DOMAIN>`, `k8s.<BASE_DOMAIN>`, `ghcr.<BASE_DOMAIN>`, `gcr.<BASE_DOMAIN>`, `quay.<BASE_DOMAIN>`, `npm.<BASE_DOMAIN>`, and `pypi.<BASE_DOMAIN>`. Set `BASE_DOMAIN` in `.env` or in the process environment; no Caddyfile or script edit is needed. The value must be a DNS hostname without a scheme, port, or trailing dot.

`./scripts/setup-local.sh` reads `BASE_DOMAIN` from the process environment first, then `.env`, and maps these hostnames to `127.0.0.1`. Docker Compose passes the same base domain and each Docker connector port to Caddy. Docker hostnames route to their configured Nexus connector (`DOCKER_HTTP_PORT`, `KUBERNETES_HTTP_PORT`, `GHCR_HTTP_PORT`, `GCR_HTTP_PORT`, `QUAY_HTTP_PORT`). npm and PyPI route to Nexus port 8081 and accept only their configured repository paths (`NPM_REPOSITORY_NAME` and `PYPI_REPOSITORY_NAME`); keep those paths in client URLs.

Caddy provisions internal TLS certificates for the service hostnames. Docker and package clients must trust Caddy's local CA; see [client configuration](06-docker-client.md#trusting-the-local-caddy-ca). After changing `BASE_DOMAIN`, rerun the hosts setup script and recreate/reload Caddy so it obtains certificates for the updated hostnames.

The defaults and additional format-specific settings are documented in the matching [repository guides](repositories/README.md), and `.env.example` is the authoritative list of settings read by the provisioner. Every Docker proxy has its own connector, registry index, and optional upstream HTTP username/password settings; Ubuntu and Debian have distinct distribution and flat-layout options. Do not assign the same connector port to multiple Docker proxies.

`NEXUS_PASSWORD` and all credentials must remain in `.env`, which is excluded by `.gitignore`. Do not commit `.env`.
