#!/usr/bin/env bash

set -euo pipefail

HOSTNAME="docker.localhost"
IP="127.0.0.1"
HOSTS_FILE="/etc/hosts"

if grep -Eq "^[[:space:]]*${IP}[[:space:]]+${HOSTNAME}([[:space:]]|$)" "$HOSTS_FILE"; then
    echo "${HOSTNAME} is already configured."
    exit 0
fi

echo "Adding ${HOSTNAME} to ${HOSTS_FILE}..."

sudo sh -c "printf '%s\\t%s\\n' '${IP}' '${HOSTNAME}' >> '${HOSTS_FILE}'"

echo "${HOSTNAME} → ${IP}"
