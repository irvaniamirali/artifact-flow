# Docker Client

## Direct Nexus Test

When the Nexus connector is explicitly exposed on the host for testing, the Docker client can connect directly:

```bash
docker pull localhost:8082/alpine:latest
```

The default Compose file does not publish the connector port on the host; the normal client endpoint is Caddy.

## Hostname Test

The final endpoint is:

```text
https://docker.artifact.local
```

Therefore the expected Docker command becomes:

```bash
docker pull docker.artifact.local/library/alpine:latest
```

The Docker proxy is provisioned for anonymous pulls, so no Docker username or password is required for pulls. This applies to Docker image pulls only, not every Nexus format or operation.

If Docker already has credentials saved for this registry, remove them before testing the anonymous path:

```bash
docker logout docker.artifact.local
docker pull docker.artifact.local/library/alpine:latest
```

Logging out is only necessary when credentials were previously stored; it is not a prerequisite for anonymous pulls. `docker login` may still be needed for authenticated operations such as pushing to a repository that requires authentication.

## Additional Registries

The other proxies use separate local hostnames. Keep the image path and tag from the upstream reference after replacing only the registry hostname:

| Upstream reference | Mirror pull |
|---|---|
| `registry.k8s.io/kube-apiserver:v1.32.0` | `docker pull k8s.artifact.local/kube-apiserver:v1.32.0` |
| `ghcr.io/owner/image:tag` | `docker pull ghcr.artifact.local/owner/image:tag` |
| `gcr.io/google-containers/pause:3.1` | `docker pull gcr.artifact.local/google-containers/pause:3.1` |
| `quay.io/prometheus/prometheus:latest` | `docker pull quay.artifact.local/prometheus/prometheus:latest` |

These are explicit registry endpoints rather than transparent Docker daemon mirrors. Configure and provision all proxies with `make all`, or provision an individual repository with `make kubernetes`, `make ghcr`, `make gcr`, or `make quay`. Public images can be pulled anonymously subject to Nexus anonymous-access prerequisites. See [registry-specific behavior and authentication](repositories/registries.md).

## npm and PyPI

Caddy routes `npm.<BASE_DOMAIN>` and `pypi.<BASE_DOMAIN>` to the configured Nexus proxy repositories:

```bash
npm config set registry https://npm.artifact.local/repository/npm-proxy/
npm install express

python3 -m pip install --index-url https://pypi.artifact.local/repository/pypi-proxy/simple/ requests
```

Replace `artifact.local` and the default repository names with the configured `BASE_DOMAIN`, `NPM_REPOSITORY_NAME`, and `PYPI_REPOSITORY_NAME` when customized. These hosts use Nexus port 8081 internally, and Caddy permits only each configured repository path.

## Trusting the Local Caddy CA

Caddy issues internal certificates; Docker clients must trust its local CA. If a pull fails with an x509/certificate verification error, export the generated root certificate:

```bash
docker cp caddy:/data/caddy/pki/authorities/local/root.crt ./caddy-root.crt
```

Import `caddy-root.crt` into the trust store used by the Docker daemon on the host, then restart Docker if required by that platform. Do not mark the registry as insecure or disable TLS verification. The local hostnames are installed by `./scripts/setup-local.sh`.

On Linux Docker Engine, install the same CA for each registry hostname and restart Docker:

```bash
BASE_DOMAIN="${BASE_DOMAIN:-artifact.local}"
for service in docker k8s ghcr gcr quay npm pypi; do
  registry="${service}.${BASE_DOMAIN}"
  sudo mkdir -p "/etc/docker/certs.d/${registry}"
  sudo cp caddy-root.crt "/etc/docker/certs.d/${registry}/ca.crt"
done
sudo systemctl restart docker
```

For Docker Desktop, add `caddy-root.crt` to the host operating system's trusted root certificate store and restart Docker Desktop. The exact UI steps depend on the host OS.

## Local Hostnames

The hostname resolves to:

```text
127.0.0.1 for each service hostname under `BASE_DOMAIN`
```

using `/etc/hosts`.

The helper script:

```bash
./scripts/setup-local.sh
```

configures all seven Docker/npm/PyPI service entries.

## Registry Endpoints

Use the explicit local hostname for each registry. Docker Hub uses `docker.<BASE_DOMAIN>`; the additional Docker registry hostnames select their corresponding upstream proxy:

Pulls use the matching Nexus proxy, which serves cached content or fetches it from that registry's configured upstream.

## Important

Test each registry explicitly using its mirror hostname:

```text
k8s.artifact.local
ghcr.artifact.local
gcr.artifact.local
quay.artifact.local
```

These are not configured as daemon-wide Docker Hub mirrors; use the corresponding hostname in each image reference. Replace `artifact.local` with the configured base domain if customized.

## Nexus Prerequisites

Repository provisioning enables anonymous pulls for each managed Docker repository. Nexus must also have **Global Anonymous Access** enabled, the **Docker Bearer Token Realm** active, and the anonymous user granted a repository read privilege such as `nx-repository-view-*-*-read`. Provisioning reports these global prerequisites but does not change them.
