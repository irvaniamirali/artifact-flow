# Setup

## Requirements

The project requires:

* Docker Engine or Docker Desktop
* Git

The stack is designed to run on any platform supported by the Docker images used by the project.

No host-specific runtime dependencies are required.

## Clone the Repository

```bash
git clone https://github.com/irvaniamirali/docker-registry-cache.git
cd docker-registry-cache
```

## Configure the Local Hostname

The registry is exposed locally through:

```text
docker.localhost
```

Run the setup script:

```bash
./scripts/setup-local.sh
```

The script configures the local hostname:

```text
127.0.0.1 docker.localhost
```

in the system hosts file if the entry does not already exist.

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

The Docker Registry endpoint is intentionally not exposed directly on the host.

Docker clients access the registry through:

```text
https://docker.localhost
```

The final request flow is:

```text
Docker Client
     │
     ▼
docker.localhost
     │
     ▼
   Caddy
     │
     ▼
   Nexus
     │
     ▼
docker-proxy
     │
     ▼
 Docker Hub
```

## Persistent Data

Nexus uses the Docker volume:

```text
nexus-data
```

The volume contains:

* Nexus configuration
* Repository metadata
* Cached Docker artifacts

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
