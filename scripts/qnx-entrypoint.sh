#!/usr/bin/env bash

set -euo pipefail

QNX_INSTALLATION="${QNX_INSTALLATION:-/opt/qnx800}"
QNX_ENV_FILE="${QNX_INSTALLATION}/qnxsdp-env.sh"

if [[ "${1:-}" == "qnx-init" ]]; then
    exec /usr/local/bin/qnx-init
fi

if [[ -f "${QNX_ENV_FILE}" ]]; then
    source "${QNX_ENV_FILE}"
    unset QNXLM_LICENSE_FILE
fi

if [[ "$#" -eq 0 ]]; then
    set -- bash
fi

exec "$@"
