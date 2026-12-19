# Docker Proxy

REST creation endpoint: `POST /service/rest/v1/repositories/docker/proxy`

## Configuration

| Variable | Default | Required | Description |
|---|---:|---:|---|
| `DOCKER_REPOSITORY_NAME` | `docker-proxy` | Yes | Repository name |
| `DOCKER_REMOTE_URL` | `https://registry-1.docker.io` | Yes | Docker registry remote |
| `DOCKER_BLOB_STORE` | `default` | No | Blob store |
| `DOCKER_HTTP_PORT` | `8082` | No | Nexus Docker HTTP connector port |
| `DOCKER_HTTPS_PORT` | empty | No | Optional Nexus Docker HTTPS connector port |
| `DOCKER_V1_ENABLED` | `false` | No | Enable Docker Registry API v1 |
| `DOCKER_INDEX_TYPE` | `HUB` | No | Docker index type: `HUB`, `REGISTRY`, or `SITE` per Nexus API |
| `DOCKER_INDEX_URL` | empty | No | Optional index URL for an index type that requires it |
| `DOCKER_PRESERVE_ENCODED_CHARACTERS` | `false` | No | Preserve encoded remote path characters |

For manual UI setup, select **Repositories → Create repository → docker (proxy)**. The default name is `docker-proxy`, the upstream is `https://registry-1.docker.io`, and the default blob store is `default`.

## Anonymous Pulls

Provisioning enables anonymous pulls independently for every Docker repository it manages. In Nexus 3.95.2's Docker proxy API, the repository-level UI option maps to the inverse API property `docker.forceBasicAuth=false` in the `docker` object; the API does not expose a property literally named `allowAnonymousPulls`. This repository property is independent of connector/routing configuration.

For an existing repository, provisioning reads `GET /service/rest/v1/repositories/docker/proxy/{repositoryName}`, constructs the `PUT` body from the live Swagger request schema, changes only `docker.forceBasicAuth`, and reads the repository again to verify the result. Unsupported schemas or missing fields fail with an error rather than being treated as success.

Older `.env` files may still contain `DOCKER_FORCE_BASIC_AUTH`; the provisioner no longer reads that setting and always configures managed Docker proxy repositories for anonymous pulls.

Docker pulls do not require a Docker username or password after provisioning, provided the global prerequisites below are satisfied:

1. Enable **Global Anonymous Access** in Nexus.
2. Activate the **Docker Bearer Token Realm** (`DockerToken`).
3. Give the configured anonymous user a repository read privilege, such as `nx-repository-view-*-*-read` or a Docker-repository-specific read privilege.

The provisioner checks these prerequisites and reports missing or unverifiable settings; it does not change global security configuration. The repository-level checkbox alone is insufficient if global anonymous access, the realm, or read permissions are missing.

See Sonatype's [Docker Authentication](https://help.sonatype.com/en/docker-authentication.html) guidance and [REST API documentation](https://help.sonatype.com/en/automation.html). The implementation checks the running instance's `/service/rest/swagger.json` before using the repository API.

Pull without logging in:

```bash
docker pull docker.artifact.local/library/alpine:latest
```

If Docker previously saved credentials for this registry, remove them once before verifying anonymous behavior:

```bash
docker logout docker.artifact.local
docker pull docker.artifact.local/library/alpine:latest
```

`docker logout` is only needed when credentials are already stored; it is not a prerequisite for anonymous pulls. `docker login` may still be required for authenticated operations such as pushing to a repository that requires authentication.

Optional HTTP username authentication:

| Variable | Default | Required | Description |
|---|---:|---:|---|
| `DOCKER_HTTP_AUTH_TYPE` | empty | No | Set to `USERNAME` to enable |
| `DOCKER_HTTP_USERNAME` | empty | When auth enabled | Remote username |
| `DOCKER_HTTP_PASSWORD` | empty | When auth enabled | Remote password |
| `DOCKER_HTTP_PREEMPTIVE` | `false` | No | Send credentials preemptively |

Provision:

```bash
./scripts/docker.sh
```

The Docker HTTP connector is inside Nexus and must be listening on `DOCKER_HTTP_PORT`. Caddy is a separate reverse proxy and is not a Nexus connector. Public Docker traffic uses `https://docker.<BASE_DOMAIN>` (default `https://docker.artifact.local`); Caddy forwards to `nexus:<DOCKER_HTTP_PORT>`.

## Connector and Authentication

The Nexus Docker connector port is configured by `DOCKER_HTTP_PORT`; the project's Caddy proxy forwards to that port inside the Docker network. This connector is distinct from Caddy's public HTTPS endpoint. Anonymous pulls need the Docker Bearer Token Realm active, in addition to the repository setting described above.

For manual testing when the connector is exposed locally:

```bash
docker pull localhost:8082/alpine:latest
curl -i http://localhost:8082/v2/
```

The first successful pull fetches from the remote registry and caches content; later pulls may use Nexus's cache.

See also the project [architecture](../01-architecture.md), [Caddy](../05-caddy.md), [Docker client](../06-docker-client.md), and [troubleshooting](../07-troubleshooting.md) guides.
