# Setup

## Requirements

The project requires:

* Docker Engine or Docker Desktop
* Git
* Python 3 (standard library only) to run repository provisioning scripts

The stack is designed to run on any platform supported by the Docker images used by the project. Python has no third-party package requirements.

## Clone the Repository

```bash
git clone https://github.com/irvaniamirali/docker-registry-cache.git
cd docker-registry-cache
```

## Configure the Local Service Domain

The default base domain is `artifact.local`; service hostnames are:

```text
docker.artifact.local
k8s.artifact.local
ghcr.artifact.local
gcr.artifact.local
quay.artifact.local
npm.artifact.local
pypi.artifact.local
```

Customize the shared domain by setting `BASE_DOMAIN` in `.env`, or exporting it when running the setup script and Docker Compose. For example, `BASE_DOMAIN=mirror.example ./scripts/setup-local.sh` and `BASE_DOMAIN=mirror.example docker compose up -d`. The Compose service hostnames and the hosts-file setup both use this value.

Run the setup script:

```bash
./scripts/setup-local.sh
```

The script configures all seven existing Caddy service hostnames:

```text
127.0.0.1 docker.artifact.local
127.0.0.1 k8s.artifact.local
127.0.0.1 ghcr.artifact.local
127.0.0.1 gcr.artifact.local
127.0.0.1 quay.artifact.local
127.0.0.1 npm.artifact.local
127.0.0.1 pypi.artifact.local
```

in the system hosts file if each hostname does not already resolve through a matching entry.

The script is idempotent and can safely be executed multiple times.

## Start the Stack

Start the services manually:

```bash
docker compose up -d
```

Check the running containers:

```bash
docker compose ps
```

Check Nexus logs:

```bash
docker logs nexus
```

Check Caddy logs:

```bash
docker logs caddy
```

## Stop the Stack

Stop and remove the containers:

```bash
docker compose down
```

The persistent Nexus volume is preserved.

Start the stack again whenever it is needed:

```bash
docker compose up -d
```

The project intentionally does not configure a container restart policy. The services therefore do not start automatically when the Docker daemon starts.

## Nexus Administration

The Nexus administration interface is available at:

```text
http://localhost:8081
```

The Docker Registry connectors are intentionally not exposed directly on the host.

Docker clients access the registry proxies through:

```text
https://docker.artifact.local
https://k8s.artifact.local
https://ghcr.artifact.local
https://gcr.artifact.local
https://quay.artifact.local
https://npm.artifact.local
https://pypi.artifact.local
```

Trust Caddy's local root CA in the Docker host if it is not already trusted; see [Docker client configuration](06-docker-client.md#trusting-the-local-caddy-ca).

The final request flow is:

```mermaid
flowchart TD
    DockerClient["Docker Client"] -->|"HTTPS"| DockerHost["Registry-specific hostname"]
    DockerHost --> Caddy["Caddy"]
    Caddy -->|"Dedicated internal connector"| Nexus["Nexus"]
    Nexus --> DockerProxy["Matching Docker proxy"]
    DockerProxy --> Upstream["Matching registry"]
```

Use the ecosystem-specific scripts to provision repositories after Nexus startup and onboarding. See the [repository documentation index](repositories/README.md) for commands and client configuration.

## Persistent Data

Nexus uses the Docker volume:

```text
nexus-data
```

The volume contains:

* Nexus configuration
* Repository metadata
* Cached artifacts from all configured proxy repositories, including Docker images

Removing the containers does not remove the volume.

To remove the persistent data as well, explicitly remove the volume:

```bash
docker compose down -v
```

> **Warning:** Removing the volume permanently deletes the Nexus configuration and cached artifacts.

## Resource Philosophy

The project is intentionally designed with a minimal runtime footprint.

The stack consists of:

* One Nexus container
* One Caddy container
* One persistent Nexus volume

It does not require:

* A separate database
* Kubernetes
* A dedicated Docker Registry
* Nginx or another reverse proxy
* An external service
* An orchestration platform

The services are started manually when the local registry cache is needed.
