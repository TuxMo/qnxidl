#!/usr/bin/env bash

set -euo pipefail

QNX_INSTALLATION="${QNX_INSTALLATION:-/opt/qnx800}"
QNX_SOFTWARE_CENTER="${QNX_SOFTWARE_CENTER:-/opt/qnx/qnxsoftwarecenter/qnxsoftwarecenter_clt}"
QNX_BASELINE="${QNX_BASELINE:-com.qnx.qnx800}"

if [[ ! -x "${QNX_SOFTWARE_CENTER}" ]]; then
    echo "QNX Software Center is unavailable: ${QNX_SOFTWARE_CENTER}" >&2
    exit 1
fi

if [[ ! -w /root/.qnx ]]; then
    echo "Mount a writable local directory at /root/.qnx before initializing QNX." >&2
    exit 1
fi

if [[ ! -d "${QNX_INSTALLATION}" || ! -w "${QNX_INSTALLATION}" ]]; then
    echo "Mount a writable local directory at ${QNX_INSTALLATION} before initializing QNX." >&2
    exit 1
fi

printf 'myQNX email: '
read -r MYQNX_USER

read -r -s -p 'myQNX password: ' MYQNX_PASSWORD
printf '\n'

read -r -s -p 'QNX license key: ' QNX_LICENSE_KEY
printf '\n'

if [[ -z "${MYQNX_USER}" || -z "${MYQNX_PASSWORD}" || -z "${QNX_LICENSE_KEY}" ]]; then
    echo "All three values are required." >&2
    exit 1
fi

echo "Activating the license through QNX Software Center..."
"${QNX_SOFTWARE_CENTER}" \
    -myqnx.user "${MYQNX_USER}" \
    -myqnx.password "${MYQNX_PASSWORD}" \
    -addLicenseKey "${QNX_LICENSE_KEY}"

unset QNX_LICENSE_KEY

echo "Mirroring QNX SDP 8 repository metadata..."
"${QNX_SOFTWARE_CENTER}" \
    -myqnx.user "${MYQNX_USER}" \
    -myqnx.password "${MYQNX_PASSWORD}" \
    -mirrorBaseline qnx800

echo "Accessible packages containing QNX SDP 8:"
"${QNX_SOFTWARE_CENTER}" \
    -myqnx.user "${MYQNX_USER}" \
    -myqnx.password "${MYQNX_PASSWORD}" \
    -listAccessible \
    | grep -i 'qnx800\|sdp 8' || true

printf 'SDP baseline [%s]: ' "${QNX_BASELINE}"
read -r requested_baseline
QNX_BASELINE="${requested_baseline:-${QNX_BASELINE}}"

echo "Installing ${QNX_BASELINE} into ${QNX_INSTALLATION}..."
if [[ ! -f "${QNX_INSTALLATION}/qnxsdp-env.sh" ]]; then
    "${QNX_SOFTWARE_CENTER}" \
        -myqnx.user "${MYQNX_USER}" \
        -myqnx.password "${MYQNX_PASSWORD}" \
        -destination "${QNX_INSTALLATION}" \
        -installBaseline "${QNX_BASELINE}"
else
    echo "Baseline already installed; skipping installation."
fi

echo "Installing the QNX AArch64 QEMU virtual target..."
"${QNX_SOFTWARE_CENTER}" \
    -myqnx.user "${MYQNX_USER}" \
    -myqnx.password "${MYQNX_PASSWORD}" \
    -destination "${QNX_INSTALLATION}" \
    -installPackage com.qnx.qnx800.target.qemuvirt

echo "Installing the QNX virtio block driver..."
"${QNX_SOFTWARE_CENTER}" \
    -myqnx.user "${MYQNX_USER}" \
    -myqnx.password "${MYQNX_PASSWORD}" \
    -destination "${QNX_INSTALLATION}" \
    -installPackage com.qnx.qnx800.target.driver.virtio.devb

if [[ ! -f "${QNX_INSTALLATION}/target/qnx/aarch64le/sbin/devb-virtio" ]]; then
    echo "QNX Software Center did not install the AArch64 virtio block driver." >&2
    echo "Check the authenticated package output above before continuing." >&2
    exit 1
fi

unset MYQNX_USER MYQNX_PASSWORD

QNX_ENV_FILE="${QNX_INSTALLATION}/qnxsdp-env.sh"
if [[ ! -f "${QNX_ENV_FILE}" ]]; then
    echo "QNX installation completed without ${QNX_ENV_FILE}." >&2
    exit 1
fi

source "${QNX_ENV_FILE}"
unset QNXLM_LICENSE_FILE
qcc

echo
echo "QNX SDP and the QNX AArch64 QEMU target tools are ready."
