# Quick start

## Generate a server

```bash
uv sync
uv run qnxidl validate examples/kvstore/resmgr.yaml
uv run qnxidl generate examples/kvstore/resmgr.yaml -o build/kvstore
```

The output contains the protocol/resmgr headers, server sources, `handlers.h`,
`handlers.c`, a typed client API, a `Makefile`, and the copied YAML
specification.

## Implement behavior

Edit `build/kvstore/handlers.c`. It is preserved across regeneration.

Do not manually maintain `gen_*.c`, `gen_*.h`, or the client source; those are
generated artifacts and are overwritten.

## Compile with real QNX SDP

QNX 8.0 is unsupported as a native ARM macOS development host. Follow
[SETUP.md](SETUP.md) to use a private x86 Linux image based on a licensed,
deployed QNX SDP installation.

With the real QNX environment sourced:

```bash
uv run qnxidl build build/kvstore -v
```

## Tests

```bash
uv run pytest
```

`qnxidl verify` is currently a placeholder and should not be used as proof of
target runtime behavior.

To enable real generated-C compilation tests:

```bash
export QNXIDL_QNX_IMAGE=qnxidl-qnx800-local
export QNXIDL_QNX_LICENSE_DIR="$PWD/.qnx-state"
export QNXIDL_QNX_SDP_DIR="$PWD/.qnx-sdp"
uv run pytest
```
