# Repository Guides

The shared provisioner supports six independently provisioned Nexus proxy repositories:

| Ecosystem | Provisioning script | Guide |
|---|---|---|
| Docker | `./scripts/docker.sh` | [Docker](docker.md) |
| Helm | `./scripts/helm.sh` | [Helm](helm.md) |
| npm | `./scripts/npm.sh` | [npm](npm.md) |
| PyPI | `./scripts/pypi.sh` | [PyPI](pypi.md) |
| Ubuntu APT | `./scripts/ubuntu.sh` | [Ubuntu](ubuntu.md) |
| Debian APT | `./scripts/debian.sh` | [Debian](debian.md) |

Each script provisions only its named repository. Configuration is centralized in the project-root `.env` file; see [configuration](../04-configuration.md).
