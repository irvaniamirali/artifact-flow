# npm Proxy

REST creation endpoint: `POST /service/rest/v1/repositories/npm/proxy`

| Variable | Default | Required | Description |
|---|---:|---:|---|
| `NPM_REPOSITORY_NAME` | `npm-proxy` | Yes | Repository name |
| `NPM_REMOTE_URL` | `https://registry.npmjs.org/` | Yes | npm registry remote |
| `NPM_BLOB_STORE` | `default` | No | Blob store |

Provision and use:

```bash
./scripts/npm.sh
npm config set registry http://localhost:8081/repository/npm-proxy/
npm install express
```

The Nexus documentation warns not to change an existing npm proxy remote URL without creating a new repository, because cached data can produce 404 responses.
