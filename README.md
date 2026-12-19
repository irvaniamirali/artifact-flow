# Artifact Flow

This project runs Sonatype Nexus Repository and Caddy, and provides automated, idempotent provisioning for Docker, PyPI, npm, Helm, Ubuntu APT, and Debian APT proxy repositories.

## Architecture

```mermaid
flowchart TD
    A["Docker Client"] -->|"HTTPS"| B["docker.local"]
    B --> C["Caddy"]
    C -->|"HTTP :8082"| D["Nexus Repository"]
    D --> E["docker-proxy"]
    E --> F[("Docker Hub")]
```

## Components

* **Nexus Repository** — proxy repositories and artifact cache
* **Caddy** — local HTTPS reverse proxy
* **Docker** — image client
* **Docker Hub** — upstream registry

The setup intentionally uses as few components as possible.

## Supported Ecosystems

| Ecosystem | Script | Nexus format/type |
|---|---|---|
| Docker | `./scripts/docker.sh` | docker/proxy |
| PyPI | `./scripts/pypi.sh` | pypi/proxy |
| npm | `./scripts/npm.sh` | npm/proxy |
| Helm | `./scripts/helm.sh` | helm/proxy |
| Ubuntu | `./scripts/ubuntu.sh` | apt/proxy |
| Debian | `./scripts/debian.sh` | apt/proxy |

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

Configure the local hostname:

```bash
./scripts/setup-local.sh
```

The registry will eventually be available at:

```text
https://docker.local
```

## Documentation

* [Architecture](docs/01-architecture.md)
* [Setup](docs/02-setup.md)
* [Nexus](docs/03-nexus.md)
* [Configuration](docs/04-configuration.md)
* [Caddy](docs/05-caddy.md)
* [Docker Client](docs/06-docker-client.md)
* [Troubleshooting](docs/07-troubleshooting.md)
* [Repository documentation](docs/repositories/README.md)

## Client Configuration

Docker:

```bash
docker pull docker.local/library/alpine:latest
```

Docker proxy repositories are configured for anonymous pulls automatically. No Docker username or password is needed for pulls when Nexus Global Anonymous Access is enabled, the Docker Bearer Token Realm is active, and the anonymous user has repository read permission. If the client has previously stored credentials for this registry, remove them before testing:

```bash
docker logout docker.local
docker pull docker.local/library/alpine:latest
```

`docker logout` is only necessary when credentials are already stored; it is not required for anonymous pulls. `docker login` may still be needed for authenticated operations such as pushing to a repository that requires authentication. This setting applies to Docker pulls only, not all package formats or operations.

PyPI:

```bash
python3 -m pip install --index-url http://localhost:8081/repository/pypi-proxy/simple requests
```

npm:

```bash
npm config set registry http://localhost:8081/repository/npm-proxy/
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
