# Ubuntu APT Proxy

REST creation endpoint: `POST /service/rest/v1/repositories/apt/proxy`

| Variable | Default | Required | Description |
|---|---:|---:|---|
| `UBUNTU_REPOSITORY_NAME` | `ubuntu-proxy` | Yes | Repository name |
| `UBUNTU_REMOTE_URL` | `http://archive.ubuntu.com/ubuntu/` | Yes | Ubuntu archive remote |
| `UBUNTU_BLOB_STORE` | `default` | No | Blob store |
| `UBUNTU_DISTRIBUTION` | `jammy` | Required if enforced | Distribution such as `jammy` or `noble` |
| `UBUNTU_ENFORCE_DISTRIBUTION` | `false` | No | Restrict client access to `UBUNTU_DISTRIBUTION` |
| `UBUNTU_FLAT` | `false` | No | Use flat layout instead of `dists` layout |

Provision:

```bash
./scripts/ubuntu.sh
```

Example `/etc/apt/sources.list.d/nexus.list`:

```text
deb [trusted=yes] http://localhost:8081/repository/ubuntu-proxy jammy main restricted universe multiverse
```

Nexus serves upstream metadata unless APT signing is separately configured in Nexus. See the [Nexus setup guide](../03-nexus.md).
