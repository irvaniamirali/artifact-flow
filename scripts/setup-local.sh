#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

BASE_DOMAIN="${BASE_DOMAIN:-$(python3 -c 'from src.provisioner.config import Config; print(Config().get("BASE_DOMAIN"))')}"
if [[ ! "$BASE_DOMAIN" =~ ^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?)*$ ]]; then
    echo "BASE_DOMAIN must be a DNS hostname without a scheme, port, or trailing dot." >&2
    exit 1
fi

IP="127.0.0.1"
HOSTS_FILE="${HOSTS_FILE:-/etc/hosts}"
SUBDOMAINS=(
    "docker"
    "k8s"
    "ghcr"
    "gcr"
    "quay"
    "npm"
    "pypi"
)

for SUBDOMAIN in "${SUBDOMAINS[@]}"; do
    HOSTNAME="${SUBDOMAIN}.${BASE_DOMAIN}"
    if awk -v ip="$IP" -v host="$HOSTNAME" '
        $1 == ip {
            for (i = 2; i <= NF; i++) {
                if ($i == host) found = 1
            }
        }
        END { exit !found }
    ' "$HOSTS_FILE"; then
        echo "${HOSTNAME} is already configured."
        continue
    fi

    echo "Adding ${HOSTNAME} to ${HOSTS_FILE}..."
    if [[ -w "$HOSTS_FILE" ]]; then
        printf '%s\t%s\n' "$IP" "$HOSTNAME" >> "$HOSTS_FILE"
    else
        sudo sh -c 'printf "%s\t%s\n" "$1" "$2" >> "$3"' _ "$IP" "$HOSTNAME" "$HOSTS_FILE"
    fi
done

echo "Service hostnames under ${BASE_DOMAIN} resolve to ${IP}."
