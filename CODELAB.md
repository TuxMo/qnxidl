# Codelab: generate a QNX resource manager

This short walkthrough covers YAML validation, C generation, local handler
implementation, and compilation inside the licensed QNX SDP container.

It does not claim a target runtime test. Real QNX compilation requires a
licensed SDP environment as described in [SETUP.md](SETUP.md).

## 1. Install qnxidl

The published CLI supports Python 3.11 and newer:

```bash
python -m pip install qnxidl
qnxidl --help
```

Clone this repository for the example specifications:

```bash
git clone https://github.com/TuxMo/qnxidl.git
cd qnxidl
```

## 2. Inspect an example

```bash
cat examples/kvstore/resmgr.yaml
```

The specification describes:

- the mount path;
- runtime concurrency;
- read/write capabilities;
- custom protocol types;
- devctl commands and their directions.

## 3. Validate

```bash
qnxidl validate examples/kvstore/resmgr.yaml
```

Validation catches invalid C identifiers, missing direction types, unknown
type references, and incompatible concurrency settings.

## 4. Generate

```bash
qnxidl generate \
  examples/kvstore/resmgr.yaml \
  -o build/kvstore
```

Inspect:

- `gen_kvstore_protocol.h` for custom types and devctl macros;
- `gen_kvstore_resmgr.h` for attributes and OCB definitions;
- `gen_devctl.c` for command dispatch;
- `kvstore_client.c` for client wrappers;
- `handlers.c` for the developer-owned command implementations.

## 5. Implement one command

Open `build/kvstore/handlers.c` and implement the generated handler stubs.
For QNX, preserve the expected message reply semantics and copy output before
calling `_RESMGR_PTR`.

Regenerate the same output directory and confirm your `handlers.c` edits remain.

## 6. Compile against QNX SDP 8

Build a private x86 Linux QNX image by following [SETUP.md](SETUP.md), then:

```bash
make -C /workspace/build/kvstore
```

Only report this as QNX-verified after:

1. `qcc` passes the real license check;
2. the server and client compile with SDP 8 headers/libraries;
3. binaries are deployed to a QNX 8 target or VM;
4. device open, devctl, read/write, and cancellation behavior are exercised.

## 7. Run regression tests

For contributors working from the repository:

```bash
uv sync
uv run pytest
```

With `QNXIDL_QNX_IMAGE`, `QNXIDL_QNX_LICENSE_DIR`, and `QNXIDL_QNX_SDP_DIR`
configured, the suite runs generated-C compilation inside the real QNX
container. Without the private image and initialized SDP, the Python suite
skips real C compilation; it never substitutes host headers.
