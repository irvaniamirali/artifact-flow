# npm Proxy

REST creation endpoint: `POST /service/rest/v1/repositories/npm/proxy`

| Variable | Default | Required | Description |
|---|---:|---:|---|
| `NPM_REPOSITORY_NAME` | `npm-proxy` | Yes | Nexus proxy name; Caddy routes this repository path |
| `NPM_REMOTE_URL` | `https://registry.npmjs.org/` | Yes | npm registry remote |
| `NPM_BLOB_STORE` | `default` | No | Blob store |

Provision and use:

```bash
./scripts/npm.sh
npm config set registry https://npm.artifact.local/repository/npm-proxy/
npm install express
```

Caddy serves this proxy at `npm.<BASE_DOMAIN>` (default `npm.artifact.local`) and permits requests only under `/repository/<NPM_REPOSITORY_NAME>/`. Include that repository path in the registry URL. Customize the shared domain with `BASE_DOMAIN`; run `./scripts/setup-local.sh` to map the hostname and trust Caddy's local CA in the package client host.

The Nexus documentation warns not to change an existing npm proxy remote URL without creating a new repository, because cached data can produce 404 responses.
