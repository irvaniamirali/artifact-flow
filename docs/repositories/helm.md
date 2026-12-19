# Helm Proxy

REST creation endpoint: `POST /service/rest/v1/repositories/helm/proxy`

| Variable | Default | Required | Description |
|---|---:|---:|---|
| `HELM_REPOSITORY_NAME` | `helm-proxy` | Yes | Repository name |
| `HELM_REMOTE_URL` | `https://charts.helm.sh/stable` | Yes | Helm chart remote |
| `HELM_BLOB_STORE` | `default` | No | Blob store |

Provision and use:

```bash
./scripts/helm.sh
helm repo add nexus http://localhost:8081/repository/helm-proxy
helm repo update
```
