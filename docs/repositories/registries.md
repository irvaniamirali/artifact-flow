# Additional Docker Registry Proxies

These are four independent Nexus `docker/proxy` repositories. Caddy selects each repository by hostname and forwards to its dedicated internal Docker connector. After changing the registry hostname, keep the upstream image path and tag unchanged; no path rewriting is required.

| Upstream | Nexus repository | Local mirror endpoint | Provision |
|---|---|---|---|
| `https://registry.k8s.io` | `kubernetes-proxy` | `k8s.artifact.local` | `make kubernetes` |
| `https://ghcr.io` | `ghcr-proxy` | `ghcr.artifact.local` | `make ghcr` |
| `https://gcr.io` | `gcr-proxy` | `gcr.artifact.local` | `make gcr` |
| `https://quay.io` | `quay-proxy` | `quay.artifact.local` | `make quay` |

`make all` provisions these alongside the existing Docker Hub, package, and APT proxies. Run `./scripts/setup-local.sh` to map every local hostname to `127.0.0.1`. These endpoints use Caddy's internal HTTPS certificate; the Docker daemon must trust the local Caddy CA (see [Docker client setup](../06-docker-client.md#trusting-the-local-caddy-ca)).

All four proxies use Nexus Docker `indexType=REGISTRY`, with the upstream host as `indexUrl`. Their connector ports default to Kubernetes 8083, GHCR 8084, GCR 8085, and Quay 8086. Ports are internal to the Compose network, not published on the host. The port, repository name, remote URL, blob store, and optional upstream credentials can be overridden with the matching prefix in `.env`; see [configuration](../04-configuration.md).

## Kubernetes

Upstream: `registry.k8s.io`  
Mirror: `k8s.artifact.local`  
Provision: `./scripts/kubernetes.sh` or `make kubernetes`

```bash
docker pull k8s.artifact.local/kube-apiserver:v1.32.0
docker pull k8s.artifact.local/pause:3.10
```

The public Kubernetes registry can be pulled anonymously. The image path is passed through unchanged.

## GitHub Container Registry

Upstream: `ghcr.io`  
Mirror: `ghcr.artifact.local`  
Provision: `./scripts/ghcr.sh` or `make ghcr`

```bash
docker pull ghcr.artifact.local/owner/image:tag
```

Public GHCR packages can be pulled anonymously. For private packages, configure the GHCR Nexus proxy's upstream credentials in `.env`:

```dotenv
GHCR_HTTP_AUTH_TYPE=USERNAME
GHCR_HTTP_USERNAME=your-github-username
GHCR_HTTP_PASSWORD=your-personal-access-token
```

The token needs package read access (for classic PATs, `read:packages`). Keep the token private and do not commit `.env`. The provisioner supports upstream HTTP username/password authentication; it does not create GitHub credentials or change package visibility.

## Google Container Registry

Upstream: `gcr.io`  
Mirror: `gcr.artifact.local`  
Provision: `./scripts/gcr.sh` or `make gcr`

```bash
docker pull gcr.artifact.local/google-containers/pause:3.1
```

Public GCR images can be pulled anonymously. Private GCR access normally relies on Google OAuth or service-account credentials. The provisioner only exposes Nexus's static HTTP username/password authentication for upstream registries; it does not implement Google OAuth token exchange. Private GCR pulls therefore require separate verification against the target Nexus and credential setup and are not guaranteed by this project.

## Quay

Upstream: `quay.io`  
Mirror: `quay.artifact.local`  
Provision: `./scripts/quay.sh` or `make quay`

```bash
docker pull quay.artifact.local/prometheus/prometheus:latest
```

Public Quay repositories can be pulled anonymously. For a private repository, configure upstream credentials only if your Quay account or robot token is accepted by Nexus as HTTP username/password:

```dotenv
QUAY_HTTP_AUTH_TYPE=USERNAME
QUAY_HTTP_USERNAME=your-quay-user-or-robot
QUAY_HTTP_PASSWORD=your-quay-token
```

The exact credentials and repository permissions are controlled by Quay. Store secrets only in `.env`; do not commit them.

## Pull Authentication and Existing Settings

Clients pull anonymously from the local proxies when Nexus Global Anonymous Access, the Docker Bearer Token Realm, and anonymous-user repository read permission are configured. Provisioning checks these prerequisites and configures each repository for anonymous pulls, but does not change Nexus-wide security settings. A local `docker login` is not a substitute for missing Nexus anonymous-read permissions.

Each proxy has a distinct Nexus connector and local hostname; do not reuse a connector port. The hostname prefix remains stable when `BASE_DOMAIN` is customized. As with other existing repositories, detected configuration drift is reported and only updated when `NEXUS_UPDATE_EXISTING=true`.
