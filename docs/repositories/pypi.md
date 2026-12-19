# PyPI Proxy

REST creation endpoint: `POST /service/rest/v1/repositories/pypi/proxy`

| Variable | Default | Required | Description |
|---|---:|---:|---|
| `PYPI_REPOSITORY_NAME` | `pypi-proxy` | Yes | Nexus proxy name; Caddy routes this repository path |
| `PYPI_REMOTE_URL` | `https://pypi.org/` | Yes | Public or mirror Simple API root |
| `PYPI_BLOB_STORE` | `default` | No | Blob store |

Provision and use:

```bash
./scripts/pypi.sh
python3 -m pip install --index-url https://pypi.artifact.local/repository/pypi-proxy/simple/ requests
```

Caddy serves this proxy at `pypi.<BASE_DOMAIN>` (default `pypi.artifact.local`) and permits requests only under `/repository/<PYPI_REPOSITORY_NAME>/`. Include the repository path and `/simple/` in the index URL. Customize the shared domain with `BASE_DOMAIN`; run `./scripts/setup-local.sh` to map the hostname and trust Caddy's local CA in the package client host.
