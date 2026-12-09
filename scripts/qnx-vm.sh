#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VM_DIR="${ROOT}/.qnx-vm"
PID_FILE="${VM_DIR}/output/qemu.pid"
SSH_PORT="${QNXIDL_QNX_SSH_PORT:-2222}"
QEMU_BIN="${QNXIDL_QEMU_BIN:-}"
IMAGE="${QNXIDL_QNX_IMAGE:-qnxidl-qnx800-local}"
AARCH64_VERSION="${QNXIDL_QNX_AARCH64_VERSION:-8}"
REQUESTED_ARCH="${QNXIDL_QNX_VM_ARCH:-aarch64le}"

vm_pid() {
    [[ -f "${PID_FILE}" ]] || return 1
    cat "${PID_FILE}"
}

vm_running() {
    local pid
    pid="$(vm_pid)" || return 1
    kill -0 "${pid}" 2>/dev/null
}

require_prepared() {
    if [[ ! -f "${VM_DIR}/output/ifs.bin" \
       || ! -f "${VM_DIR}/output/disk-qemu.vmdk" ]]; then
        echo "QNX VM is not prepared. Run: $0 prepare" >&2
        exit 1
    fi
}

case "${1:-}" in
    prepare)
        if [[ "${2:-}" != "" ]]; then
            REQUESTED_ARCH="$2"
        fi
        if [[ "${REQUESTED_ARCH}" != "aarch64le" && "${REQUESTED_ARCH}" != "x86_64" ]]; then
            echo "Architecture must be aarch64le or x86_64." >&2
            exit 2
        fi
        if [[ -d "${VM_DIR}" ]]; then
            echo "VM state already exists at ${VM_DIR}." >&2
            exit 1
        fi
        mkdir "${VM_DIR}"
        mkdir -p "${ROOT}/.qnx-ssh"
        if [[ ! -f "${ROOT}/.qnx-ssh/id_ed25519" ]]; then
            ssh-keygen -q -t ed25519 -N '' -f "${ROOT}/.qnx-ssh/id_ed25519"
        fi
        docker run --rm \
            --platform linux/amd64 \
            -e "AARCH64_VERSION=${AARCH64_VERSION}" \
            -v "${ROOT}/.qnx-state:/root/.qnx" \
            -v "${ROOT}/.qnx-sdp:/opt/qnx800:ro" \
            -v "${VM_DIR}:/workspace" \
            -v "${ROOT}/.qnx-ssh:/workspace-ssh:ro" \
            "${IMAGE}" bash -lc \
            'source /opt/qnx800/qnxsdp-env.sh
             cd /workspace
             if [ "$1" = "x86_64" ]; then
                 mkqnximage --type=qemu --arch=x86_64 --graphics=no --data-size=512 --sys-size=256 --ssh-ident=/workspace-ssh/id_ed25519.pub --build
             else
                 mkqnximage --type=qemu --arch=aarch64le --aarch64-version="$AARCH64_VERSION" --graphics=no --data-size=512 --sys-size=256 --ssh-ident=/workspace-ssh/id_ed25519.pub --build
             fi' "$REQUESTED_ARCH"
        ;;
    start)
        require_prepared
        arch="$(awk -F"'" '/^OPT_ARCH=/{print $2}' "${VM_DIR}/local/options")"
        arch_version="$(awk -F"'" '/^OPT_AARCH64_VERSION=/{print $2}' "${VM_DIR}/local/options")"
        if [[ -z "${QEMU_BIN}" ]]; then
            if [[ "${arch}" == "aarch64le" ]]; then
                QEMU_BIN=qemu-system-aarch64
            else
                QEMU_BIN=qemu-system-x86_64
            fi
        fi
        command -v "${QEMU_BIN}" >/dev/null 2>&1 || {
            echo "Install host QEMU first: brew install qemu" >&2
            exit 1
        }
        if vm_running; then
            echo "QNX VM is already running with PID $(vm_pid)." >&2
            exit 1
        fi

        cd "${VM_DIR}"
        if [[ "${arch}" == "aarch64le" ]]; then
            machine_args=(-machine virt-7.2,gic-version=3,its=off -cpu host)
            accelerator=hvf
            if [[ "${arch_version}" == "8" ]]; then
                machine_args=(-machine virt-5.2,gic-version=2 -cpu cortex-a57)
                accelerator=tcg
            fi
            exec "${QEMU_BIN}" \
                -accel "${accelerator}" \
                "${machine_args[@]}" \
                -smp 2 \
                -m 1G \
                -drive file=output/disk-qemu.vmdk,if=none,id=drv0 \
                -device virtio-blk-device,drive=drv0 \
                -netdev "user,id=net0,hostfwd=tcp:127.0.0.1:${SSH_PORT}-:22" \
                -device virtio-net-device,netdev=net0,mac=52:54:00:2a:62:ac \
                -pidfile output/qemu.pid \
                -nographic \
                -kernel output/ifs.bin \
                -serial mon:stdio \
                -object rng-random,filename=/dev/urandom,id=rng0 \
                -device virtio-rng-device,rng=rng0 \
                -no-reboot
        fi

        exec "${QEMU_BIN}" \
            -accel tcg \
            -cpu max \
            -drive file=output/disk-qemu.vmdk,if=ide,id=drv0 \
            -netdev "user,id=net0,hostfwd=tcp:127.0.0.1:${SSH_PORT}-:22" \
            -device virtio-net-pci,netdev=net0,mac=52:54:00:91:01:ea \
            -pidfile output/qemu.pid \
            -nographic \
            -kernel output/ifs.bin \
            -serial mon:stdio \
            -object rng-random,filename=/dev/urandom,id=rng0 \
            -device virtio-rng-pci,rng=rng0 \
            -vga none \
            -smp 8 \
            -m 4G \
            -no-reboot
        ;;
    ssh)
        shift
        exec ssh -p "${SSH_PORT}" \
            -i "${ROOT}/.qnx-ssh/id_ed25519" \
            -o IdentitiesOnly=yes \
            -o StrictHostKeyChecking=no \
            -o UserKnownHostsFile=/dev/null \
            root@127.0.0.1 "$@"
        ;;
    status)
        if vm_running; then
            echo "QNX VM running with PID $(vm_pid)"
        else
            echo "QNX VM stopped"
        fi
        ;;
    stop)
        if ! vm_running; then
            echo "QNX VM is not running." >&2
            exit 1
        fi
        kill "$(vm_pid)"
        rm -f "${PID_FILE}"
        ;;
    save)
        require_prepared
        archive="${2:-${ROOT}/qnxidl-qnx8-vm.tar.gz}"
        rm -f "${archive}.partial"
        tar -C "${ROOT}" -czf "${archive}.partial" .qnx-vm
        mv "${archive}.partial" "${archive}"
        echo "Raw QNX QEMU image saved to ${archive}"
        ;;
    load)
        archive="${2:-${ROOT}/qnxidl-qnx8-vm.tar.gz}"
        if [[ -d "${VM_DIR}" ]]; then
            echo "VM state already exists at ${VM_DIR}." >&2
            exit 1
        fi
        tar -C "${ROOT}" -xzf "${archive}"
        require_prepared
        echo "Loaded QNX QEMU image from ${archive}"
        ;;
    *)
        echo "Usage: $0 {prepare|start|ssh|status|stop|save [archive]|load [archive]}" >&2
        exit 2
        ;;
esac
