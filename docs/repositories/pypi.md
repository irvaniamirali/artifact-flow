# PyPI Proxy

REST creation endpoint: `POST /service/rest/v1/repositories/pypi/proxy`

| Variable | Default | Required | Description |
|---|---:|---:|---|
| `PYPI_REPOSITORY_NAME` | `pypi-proxy` | Yes | Repository name |
| `PYPI_REMOTE_URL` | `https://pypi.org/` | Yes | Public or mirror Simple API root |
| `PYPI_BLOB_STORE` | `default` | No | Blob store |

Provision and use:

```bash
./scripts/pypi.sh
python3 -m pip install --index-url http://localhost:8081/repository/pypi-proxy/simple requests
```
