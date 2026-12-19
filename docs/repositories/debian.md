# Debian APT Proxy

REST creation endpoint: `POST /service/rest/v1/repositories/apt/proxy`

| Variable | Default | Required | Description |
|---|---:|---:|---|
| `DEBIAN_REPOSITORY_NAME` | `debian-proxy` | Yes | Repository name |
| `DEBIAN_REMOTE_URL` | `http://deb.debian.org/debian/` | Yes | Debian archive remote |
| `DEBIAN_BLOB_STORE` | `default` | No | Blob store |
| `DEBIAN_DISTRIBUTION` | `stable` | Required if enforced | Distribution such as `stable`, `bookworm`, or `trixie` |
| `DEBIAN_ENFORCE_DISTRIBUTION` | `false` | No | Restrict client access to `DEBIAN_DISTRIBUTION` |
| `DEBIAN_FLAT` | `false` | No | Use flat layout instead of `dists` layout |

Provision:

```bash
./scripts/debian.sh
```

Example `/etc/apt/sources.list.d/nexus.list`:

```text
deb [trusted=yes] http://localhost:8081/repository/debian-proxy stable main
```
