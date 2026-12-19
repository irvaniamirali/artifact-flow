# Repository Guides

The shared provisioner supports ten independently provisioned Nexus proxy repositories:

| Ecosystem | Local endpoint | Provisioning script | Guide |
|---|---|---|---|
| Docker Hub | `docker.<BASE_DOMAIN>` | `./scripts/docker.sh` | [Docker](docker.md) |
| Kubernetes (`registry.k8s.io`) | `k8s.<BASE_DOMAIN>` | `./scripts/kubernetes.sh` | [Registry guide](registries.md#kubernetes) |
| GitHub Container Registry (`ghcr.io`) | `ghcr.<BASE_DOMAIN>` | `./scripts/ghcr.sh` | [Registry guide](registries.md#github-container-registry) |
| Google Container Registry (`gcr.io`) | `gcr.<BASE_DOMAIN>` | `./scripts/gcr.sh` | [Registry guide](registries.md#google-container-registry) |
| Quay (`quay.io`) | `quay.<BASE_DOMAIN>` | `./scripts/quay.sh` | [Registry guide](registries.md#quay) |
| Helm | Direct Nexus URL | `./scripts/helm.sh` | [Helm](helm.md) |
| npm | `npm.<BASE_DOMAIN>/repository/<NPM_REPOSITORY_NAME>/` | `./scripts/npm.sh` | [npm](npm.md) |
| PyPI | `pypi.<BASE_DOMAIN>/repository/<PYPI_REPOSITORY_NAME>/simple/` | `./scripts/pypi.sh` | [PyPI](pypi.md) |
| Ubuntu APT | Direct Nexus URL | `./scripts/ubuntu.sh` | [Ubuntu](ubuntu.md) |
| Debian APT | Direct Nexus URL | `./scripts/debian.sh` | [Debian](debian.md) |

Each script provisions only its named repository. Configuration is centralized in the project-root `.env` file; see [configuration](../04-configuration.md). Docker registry client endpoints and authentication details are in the [registry guide](registries.md).
