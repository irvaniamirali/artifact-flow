# Troubleshooting

## Nexus Returns 403 During Initial Setup

### Symptom

Requesting:

```bash
curl -i http://localhost:8082/v2/
```

returned:

```text
HTTP/1.1 403 Forbidden
```

with:

```text
You must accept the End User License Agreement (EULA)
```

### Cause

Nexus Community Edition had not completed its onboarding process.

### Solution

Open the Nexus UI:

```text
http://localhost:8081
```

Complete the onboarding wizard and accept the EULA.

After accepting the EULA, the Docker endpoint became available.

---

## Docker Pull Returns 401 Unauthorized

### Symptom

An anonymous `docker pull` receives:

```text
HTTP/1.1 401 Unauthorized
```

### Checks

Docker proxy provisioning sets the repository's `docker.forceBasicAuth` property to `false` and verifies it through the repository GET endpoint. If pulls still fail:

* Confirm Global Anonymous Access is enabled in Nexus.
* Confirm the Docker Bearer Token Realm (`DockerToken`) is active.
* Confirm the anonymous user's role has a read privilege for the Docker repository, such as `nx-repository-view-*-*-read`.
* Re-run `./scripts/docker.sh`; it repairs the repository-level anonymous-pull setting without resetting unrelated Docker configuration.

If Docker previously saved credentials for the registry, remove them and retry anonymously:

```bash
docker logout docker.artifact.local
docker pull docker.artifact.local/library/alpine:latest
```

`docker logout` is only necessary when credentials are already stored; it is not required for anonymous pulls. Do not use `docker login` as a workaround for missing anonymous permissions unless you intentionally want authenticated access.

---

## Docker Pull Returns `error from registry: unknown`

### Symptom

An initial pull produced:

```text
latest: Pulling from alpine
error from registry: unknown
```

### Investigation

Check Nexus logs:

```bash
docker logs nexus --tail 100
```

Also check the repository status in Nexus.

The proxy repository may temporarily enter:

```text
AUTO_BLOCKED_UNAVAILABLE
```

when the upstream registry is unreachable.

For the Kubernetes, GHCR, GCR, and Quay endpoints, also verify that the repository's configured remote URL and dedicated Nexus connector match the hostname. Refer to the [registry guide](repositories/registries.md).

### Resolution

After upstream connectivity was restored, Nexus reported:

```text
Repository status for docker-proxy changed from
AUTO_BLOCKED_UNAVAILABLE
to
AVAILABLE
```

The same pull subsequently succeeded.

---

## Verify the Proxy

Run:

```bash
docker pull localhost:8082/alpine:latest
```

A successful response should contain:

```text
Downloaded newer image
```

and a content digest.

---

## Verify Cache Behavior

Pull the image once through Nexus.

Then remove only the local Docker copy:

```bash
docker image rm localhost:8082/alpine:latest
```

Pull it again:

```bash
docker pull localhost:8082/alpine:latest
```

Nexus should be able to serve cached content instead of downloading the image again from Docker Hub.

---

## Nexus Upstream Connectivity

The Docker proxy should use:

```text
https://registry-1.docker.io
```

as its remote storage URL.

If Nexus reports:

```text
AUTO_BLOCKED_UNAVAILABLE
```

check:

* Internet connectivity
* Docker Hub accessibility
* Proxy configuration
* Nexus logs
* Repository status

Do not immediately recreate the repository. First determine whether the upstream is temporarily unavailable.

---

## Caddy Cannot Reach Nexus

Check both containers:

```bash
docker compose ps
```

Check Caddy logs:

```bash
docker logs caddy
```

Check Nexus logs:

```bash
docker logs nexus
```

Caddy should proxy to:

```text
nexus:8082
```

not:

```text
localhost:8082
```

Inside a container, `localhost` refers to the container itself.

---

## Service Hostname Does Not Resolve

Check:

```bash
dscacheutil -q host -a name docker.artifact.local
```

The expected address is:

```text
127.0.0.1
```

Run:

```bash
./scripts/setup-local.sh
```

The script adds all Docker, npm, and PyPI service hostnames for the configured `BASE_DOMAIN` to `/etc/hosts` if necessary. Check that the process environment and `.env` use the same domain as Compose.

---

## Port 8082 Is Not Accessible From the Host

This is intentional in the final architecture.

Nexus's Docker connector listens on:

```text
8082
```

but Caddy is the public entry point.

The intended flow is:

```mermaid
flowchart TD
    Host["Host"] --> DockerEndpoint["Registry hostname:443"]
    DockerEndpoint --> Caddy["Caddy"]
    Caddy -->|"Matching internal connector"| Nexus["nexus"]
```

Do not expose `8082:8082` on the host unless direct Nexus access is specifically required for debugging.

---

## Debugging Principle

When troubleshooting, test the layers independently:

```mermaid
flowchart TD
    Nexus["1. Nexus"] --> DockerProxy["2. Docker Proxy"]
    DockerProxy --> Caddy["3. Caddy"]
    Caddy --> DockerHost["4. Registry hostname"]
    DockerHost --> DockerClient["5. Docker Client"]
    DockerClient --> DockerMirror["6. Docker Mirror"]
```

Do not debug all layers simultaneously.

A successful direct Nexus pull proves the repository works.

A successful Caddy request proves the reverse proxy works.

Once Nexus and the corresponding Caddy endpoint are verified, use that service hostname in the client configuration. The Docker registry endpoints are explicit hostnames and do not require a daemon-wide mirror setting.
