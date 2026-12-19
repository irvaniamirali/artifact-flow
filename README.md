# Artifact Flow

This project runs Sonatype Nexus Repository and Caddy, and provides automated, idempotent provisioning for Docker Hub, Kubernetes, GHCR, GCR, Quay, PyPI, npm, Helm, Ubuntu APT, and Debian APT proxy repositories. Caddy exposes the Docker, npm, and PyPI proxies as service subdomains under one configurable base domain.

## Architecture

```mermaid
flowchart TD
    A["Docker / package client"] -->|"HTTPS, service subdomain"| B["Caddy"]
    B -->|"Dedicated Nexus connector or repository path"| C["Nexus Repository"]
    C --> D["Matching proxy repository"]
    D --> E[("Configured upstream")]
```

## Components

* **Nexus Repository** — proxy repositories and artifact cache
* **Caddy** — local HTTPS reverse proxy
* **Docker** — image client
* **Docker registries** — Docker Hub, Kubernetes, GHCR, GCR, and Quay upstreams

The setup intentionally uses as few components as possible.

## Supported Ecosystems

| Ecosystem | Local endpoint | Script | Nexus format/type |
|---|---|---|---|
| Docker Hub | `docker.${BASE_DOMAIN}` | `./scripts/docker.sh` | docker/proxy |
| Kubernetes | `k8s.${BASE_DOMAIN}` | `./scripts/kubernetes.sh` | docker/proxy |
| GitHub Container Registry | `ghcr.${BASE_DOMAIN}` | `./scripts/ghcr.sh` | docker/proxy |
| Google Container Registry | `gcr.${BASE_DOMAIN}` | `./scripts/gcr.sh` | docker/proxy |
| Quay | `quay.${BASE_DOMAIN}` | `./scripts/quay.sh` | docker/proxy |
| PyPI | `https://pypi.${BASE_DOMAIN}/repository/${PYPI_REPOSITORY_NAME}/simple/` | `./scripts/pypi.sh` | pypi/proxy |
| npm | `https://npm.${BASE_DOMAIN}/repository/${NPM_REPOSITORY_NAME}/` | `./scripts/npm.sh` | npm/proxy |
| Helm | Direct Nexus URL | `./scripts/helm.sh` | helm/proxy |
| Ubuntu | Direct Nexus URL | `./scripts/ubuntu.sh` | apt/proxy |
| Debian | Direct Nexus URL | `./scripts/debian.sh` | apt/proxy |

`BASE_DOMAIN` defaults to `artifact.local`. The project has no separate web dashboard, so no console endpoint is configured.

Each script provisions only its corresponding repository.

## Quick Start

## Clone the Repository

```bash
git clone https://github.com/irvaniamirali/artifact-flow.git
cd artifact-flow
```

Copy the configuration template and set the Nexus credentials:

```bash
cp .env.example .env
```

Start the stack manually:

```bash
docker compose up -d
```

Provision a repository after Nexus is ready:

```bash
make help
make docker
# Or provision every configured repository:
make all
```

`make env-example` creates `.env` from the template without replacing an existing file. Run `make validate` to validate all repository settings without contacting Nexus, and `make test` to run the test suite. `make install` installs the requirements listed in `requirements.txt` (the current provisioner uses only the Python standard library).

Stop it:

```bash
docker compose down
```

The stack does not use a Docker restart policy. Nexus and Caddy therefore do not automatically start when Docker Desktop starts.

Configure the local hostnames:

```bash
./scripts/setup-local.sh
```

The default Caddy endpoints are:

```text
https://docker.artifact.local
https://k8s.artifact.local
https://ghcr.artifact.local
https://gcr.artifact.local
https://quay.artifact.local
https://npm.artifact.local
https://pypi.artifact.local
```

Set `BASE_DOMAIN` in `.env` (or in the environment when running Compose and `setup-local.sh`) to use another domain. `./scripts/setup-local.sh` maps the generated service hostnames to `127.0.0.1`. Caddy uses its internal CA; trust that CA in Docker's host environment if needed (see [Docker client setup](docs/06-docker-client.md#trusting-the-local-caddy-ca)).

## Documentation

* [Architecture](docs/01-architecture.md)
* [Setup](docs/02-setup.md)
* [Nexus](docs/03-nexus.md)
* [Configuration](docs/04-configuration.md)
* [Caddy](docs/05-caddy.md)
* [Docker Client](docs/06-docker-client.md)
* [Troubleshooting](docs/07-troubleshooting.md)
* [Repository documentation](docs/repositories/README.md)
* [Kubernetes, GHCR, GCR, and Quay registry guide](docs/repositories/registries.md)

## Client Configuration

Docker:

```bash
docker pull docker.artifact.local/library/alpine:latest
```

Docker proxy repositories are configured for anonymous pulls automatically. No Docker username or password is needed for pulls when Nexus Global Anonymous Access is enabled, the Docker Bearer Token Realm is active, and the anonymous user has repository read permission. If the client has previously stored credentials for this registry, remove them before testing:

```bash
docker logout docker.artifact.local
docker pull docker.artifact.local/library/alpine:latest
```

`docker logout` is only necessary when credentials are already stored; it is not required for anonymous pulls. `docker login` may still be needed for authenticated operations such as pushing to a repository that requires authentication. This setting applies to Docker pulls only, not all package formats or operations.

The other registries use separate endpoints; replace only the upstream registry hostname:

```bash
docker pull k8s.artifact.local/kube-apiserver:v1.32.0
docker pull ghcr.artifact.local/owner/image:tag
docker pull gcr.artifact.local/google-containers/pause:3.1
docker pull quay.artifact.local/prometheus/prometheus:latest
```

These are explicit local registry endpoints, not Docker daemon-wide transparent mirrors. See the [registry guide](docs/repositories/registries.md) for registry-specific setup and authentication details.

PyPI:

```bash
python3 -m pip install --index-url https://pypi.artifact.local/repository/pypi-proxy/simple/ requests
```

npm:

```bash
npm config set registry https://npm.artifact.local/repository/npm-proxy/
npm install express
```

Helm:

```bash
helm repo add nexus http://localhost:8081/repository/helm-proxy
helm repo update
```

Ubuntu:

```text
deb [trusted=yes] http://localhost:8081/repository/ubuntu-proxy jammy main
```

Debian:

```text
deb [trusted=yes] http://localhost:8081/repository/debian-proxy stable main
```

Changing an upstream mirror is a `.env` edit only. Existing Nexus npm and Docker proxies can be updated explicitly with `NEXUS_UPDATE_EXISTING=true`; the provisioner otherwise reports drift and makes no changes.
