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

## Docker Returns 401 Unauthorized

### Symptom

The registry returned:

```text
HTTP/1.1 401 Unauthorized
```

### Cause

The Docker Registry endpoint requires authentication.

### Solution

Authenticate with Nexus:

```bash
docker login localhost:8082
```

Example:

```text
Username: admin
Password: ********

Login Succeeded
```

A raw `curl` request without credentials may still return `401 Unauthorized`. This is expected.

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

## `docker.localhost` Does Not Resolve

Check:

```bash
dscacheutil -q host -a name docker.localhost
```

The expected address is:

```text
127.0.0.1
```

Run:

```bash
./scripts/setup-local.sh
```

The script adds the required `/etc/hosts` entry if necessary.

---

## Port 8082 Is Not Accessible From the Host

This is intentional in the final architecture.

Nexus's Docker connector listens on:

```text
8082
```

but Caddy is the public entry point.

The intended flow is:

```text
Host
  ↓
docker.localhost:443
  ↓
Caddy
  ↓
nexus:8082
```

Do not expose `8082:8082` on the host unless direct Nexus access is specifically required for debugging.

---

## Debugging Principle

When troubleshooting, test the layers independently:

```text
1. Nexus
   ↓
2. Docker Proxy
   ↓
3. Caddy
   ↓
4. docker.localhost
   ↓
5. Docker Client
   ↓
6. Docker Mirror
```

Do not debug all layers simultaneously.

A successful direct Nexus pull proves the repository works.

A successful Caddy request proves the reverse proxy works.

Only after both are confirmed should Docker's global mirror configuration be changed.
