# QNX SDP and VM setup

## Overview

This project uses Docker only as an x86 Linux host for QNX Software Center and
the real QNX SDP cross-toolchain. The runnable target is a standalone QNX 8
AArch64 or x86-64 QEMU VM; Docker is not involved when the VM runs. No mock headers are
used.

The non-commercial single-user QNX license can be activated inside the
container for your personal development. Do not publish or share the resulting
image/SDP installation.

Host-only state is preserved locally:

```text
.qnx-state/   mounted at /root/.qnx       license activation state
.qnx-sdp/     mounted at /opt/qnx800      QNX SDP files
.qnx-vm/      workspace-local QNX guest  generated QNX VM state
.qnx-ssh/     private VM SSH identity
```

All directories are ignored by Git. The SDP and activation directories are
mounted only when QNX host tools are used.

## Why these mounts are necessary

Container files are ephemeral. Mounting local directories keeps licensed state
outside the disposable development container:

- `/root/.qnx` stores QNX Software Center and activation state.
- `/opt/qnx800` stores the installed compiler, target headers, and libraries.

Do not:

- commit either directory;
- copy activation state into an image layer;
- upload the image to a public registry;
- commit the license key or myQNX password.

## Prerequisites

- Docker Desktop with Linux/amd64 emulation
- Internet access to QNX
- A deployed myQNX SDP 8 license
- `~/Downloads/qnx-setup-2.0.4-202501021438-linux.run`

The `.run` file is the QNX Software Center 2.0.4 installer, not the SDP. The
container uses Software Center to download the real SDP after activation.

## Where the QNX VM comes from

`qnx-init` installs the QNX 8 baseline plus:

- `com.qnx.qnx800.target.qemuvirt`
- `com.qnx.qnx800.target.driver.virtio.devb`

`qnx-vm.sh prepare` then uses the official QNX `mkqnximage` tool to generate a
compact AArch64 target with a 512 MB data partition and 256 MB additional system
space. There is no separate public VM download URL.

## Build the private image

Stage the installer in an ignored local directory:

```bash
mkdir -p .qnx-installer
cp "$HOME/Downloads/qnx-setup-2.0.4-202501021438-linux.run" \
  .qnx-installer/
mkdir -p .qnx-installer/extracted
bash .qnx-installer/qnx-setup-2.0.4-202501021438-linux.run \
  --noexec --noprogress \
  --target .qnx-installer/extracted
```

Build the image:

```bash
docker build \
  --platform linux/amd64 \
  -f Dockerfile.qnx \
  -t qnxidl-qnx800-local \
  .
```

The image receives the extracted QNX Software Center files. Extracting on the
macOS host avoids extremely slow self-extraction under x86 emulation. SDP and
license state are not included, because they are managed by mounted host
directories. `.qnx-installer` is ignored by Git, so the proprietary installer
cannot be committed.

## First run: activate and install

Create the persistent local directories:

```bash
mkdir -p .qnx-state .qnx-sdp
```

Start the interactive initialization:

```bash
docker run --rm -it \
  --platform linux/amd64 \
  -v "$PWD/.qnx-state:/root/.qnx" \
  -v "$PWD/.qnx-sdp:/opt/qnx800" \
  qnxidl-qnx800-local qnx-init
```

The command prompts for:

- myQNX email;
- myQNX password;
- QNX license key;
- SDP baseline, defaulting to `com.qnx.qnx800`.

Passwords and license keys are read from the interactive terminal and are not
written to repository files. QNX Software Center itself requires them on its
command line for authenticated package operations.

When installation succeeds, the command sources `qnxsdp-env.sh` and runs
`qcc`; the expected result is `no files to process`, confirming that a real
licensed QNX environment is available.

## Normal development

Run a new container with the same mounts:

```bash
docker run --rm -it \
  --platform linux/amd64 \
  -v "$PWD/.qnx-state:/root/.qnx" \
  -v "$PWD/.qnx-sdp:/opt/qnx800:ro" \
  -v "$PWD:/workspace" \
  qnxidl-qnx800-local
```

The entrypoint sources `/opt/qnx800/qnxsdp-env.sh` automatically when the SDP is
present. The SDK mount is read-only during normal development.

For end users, install the published package and generate on the host:

```bash
python -m pip install qnxidl
qnxidl generate examples/kvstore/resmgr.yaml -o build/kvstore
```

Contributors working from a cloned repository can use the local source:

```bash
uv sync
uv run qnxidl generate examples/kvstore/resmgr.yaml -o build/kvstore
```

Compile with real QNX SDP inside the container:

```bash
qcc
make -C /workspace/build/kvstore
```

## Run the raw QNX 8 VM

The host script asks Docker's Linux SDP tools to generate the raw VM once, then
QEMU runs that VM directly on macOS:

```bash
brew install qemu
./scripts/qnx-vm.sh prepare
./scripts/qnx-vm.sh start
```

To generate and run an x86-64 target instead:

```bash
./scripts/qnx-vm.sh prepare x86_64
./scripts/qnx-vm.sh start
```

Both targets are custom compact `mkqnximage` builds. They are approximately
870 MB and do not use the 43 GB prebuilt Developer Desktop Quickstart disk.

The start command is foregrounded with a serial console. From another terminal:

```bash
./scripts/qnx-vm.sh ssh
```

The VM is about 870 MB in this minimal configuration. Its raw `ifs.bin` and
QNX disk image are in `.qnx-vm/output/`. SSH is forwarded to
`127.0.0.1:2222`; the script creates a private SSH identity under `.qnx-ssh/`.

Stop it from another terminal with:

```bash
./scripts/qnx-vm.sh stop
```

On Apple silicon, the guest is AArch64. The script uses TCG with GICv2 for this
QNX 8 VM because that matches the generated target and avoids the GICv3 startup
assertion encountered with Homebrew's HVF/QEMU combination.

This is a real QNX OS target. It is not an Ubuntu process or a QNX-emulation
library, so binaries compiled with `qcc` must still be deployed to the guest.

Default interactive VM accounts use the username as the password. For example:

```text
root / root
qnxuser / qnxuser
```

For unattended access, the script uses its generated private key, so:

```bash
./scripts/qnx-vm.sh ssh
```

does not prompt for a password.

## Move the raw VM to another machine

Stop the VM, then archive the prepared raw image:

```bash
./scripts/qnx-vm.sh save
```

On another Mac:

```bash
brew install qemu
./scripts/qnx-vm.sh load /path/to/qnxidl-qnx8-vm.tar.gz
./scripts/qnx-vm.sh start
```

The expanded raw VM runs without Docker. The archive intentionally excludes the
SDP and host activation state; those are needed only to compile and regenerate
QNX software.

## Run real-QNX integration tests

The containerized C tests need the image and the persistent license directory:

```bash
export QNXIDL_QNX_IMAGE=qnxidl-qnx800-local
export QNXIDL_QNX_LICENSE_DIR="$PWD/.qnx-state"
export QNXIDL_QNX_SDP_DIR="$PWD/.qnx-sdp"
uv run pytest
```

The tests run `qcc` and `make` against the real SDP. They skip only when that
private image is not configured; no substitute headers are used.

## Updating or repairing SDP

Run an interactive shell with the SDP mount writable:

```bash
docker run --rm -it \
  --platform linux/amd64 \
  -v "$PWD/.qnx-state:/root/.qnx" \
  -v "$PWD/.qnx-sdp:/opt/qnx800" \
  -v "$PWD:/workspace" \
  qnxidl-qnx800-local
```

Then use:

```bash
/opt/qnx/qnxsoftwarecenter/qnxsoftwarecenter_clt
```

with the appropriate QNX Software Center update options. Preserve the same two
mount paths across future container instances.

## Python-only tests

If the QNX image is not configured, Python schema/generation tests still run:

```bash
uv sync
uv run pytest
```

Do not describe that result as a real QNX compilation.
