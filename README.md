# qnxidl

[![CI](https://github.com/TuxMo/qnxidl/actions/workflows/ci.yml/badge.svg)](https://github.com/TuxMo/qnxidl/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/qnxidl.svg)](https://pypi.org/project/qnxidl/)

`qnxidl` generates QNX resource-manager C scaffolding from a declarative YAML
specification. It validates the specification, generates protocol and OCB
headers, server callbacks, devctl dispatch, client wrappers, and a Makefile.

The Python workflow is available without a QNX installation. Compiling the
generated C against QNX 8.0 requires a licensed QNX SDP installation.

## Current status

| Feature | Status |
|---|---|
| YAML schema and semantic validation | Working |
| C server and client code generation | Working |
| QNX 8 compilation | Runs through `qcc` in the private SDP container |
| QNX target execution/SSH verification | Placeholder CLI; not implemented |

C compilation tests require the private QNX SDP 8 container. They are skipped
when that container is not configured; no synthetic headers are used to turn a
host compiler result into a QNX compatibility claim.

## Prerequisites

- Python 3.11+
- A virtual environment or an isolated Python tool runner
- A licensed QNX SDP 8.0 installation to compile with `qcc`

QNX SDP 8.0 does not support an ARM macOS development host. Use a supported
x86 Linux staging environment or a Linux container populated from a deployed
SDP installation. See [SETUP.md](SETUP.md).

## Install

Install the published package:

```bash
python -m pip install qnxidl
qnxidl --help
```

Or run it in an isolated `uv` environment:

```bash
uvx qnxidl --help
```

The package requires Python 3.11 or newer. Real QNX compilation requires a
licensed QNX SDP installation; the Python package itself does not download or
redistribute licensed QNX SDK files.

### Development install

For contributors working on `qnxidl` itself:

```bash
git clone https://github.com/TuxMo/qnxidl.git
cd qnxidl
uv sync
```

Use `uv run qnxidl ...` for development commands from the cloned repository.

### Publishing

Package releases are published to
[PyPI](https://pypi.org/project/qnxidl/) with GitHub Actions Trusted
Publishing. Configure:

1. A PyPI project named `qnxidl`.
2. A GitHub Environment named `pypi`.
3. A Trusted Publisher configured for:
   - Repository: `TuxMo/qnxidl`
   - Workflow: `publish.yml`
   - Environment: `pypi`

Create a release/tag to publish:

```bash
git tag -s v0.1.0 -m "qnxidl 0.1.0"
git push origin v0.1.0
```

For a TestPyPI release, run the workflow manually; it publishes distributions
to the `testpypi` environment. GitHub Actions never stores a PyPI password or
token.

## Validate

```bash
qnxidl validate examples/kvstore/resmgr.yaml
```

## Generate

```bash
qnxidl generate examples/kvstore/resmgr.yaml -o build/kvstore
```

Generation creates:

```text
build/kvstore/
├── Makefile
├── gen_kvstore_protocol.h
├── gen_kvstore_resmgr.h
├── gen_main.c
├── gen_io.c
├── gen_devctl.c
├── handlers.h
├── handlers.c
├── kvstore_client.h
├── kvstore_client.c
└── resmgr.yaml
```

Generated headers and implementation files are overwritten on regeneration.
`handlers.c` is created only when it does not exist, so user implementation is
preserved.

## Implement handlers

`handlers.h` is generated. Put devctl behavior in `handlers.c`.

```c
int handle_set_key(
    resmgr_context_t *ctp,
    io_devctl_t *msg,
    iofunc_ocb_t *ocb
) {
    (void)ocb;
    msg->o.ret_val = EOK;
    msg->o.nbytes = 0;
    return _RESMGR_PTR(ctp, &msg->o, sizeof(msg->o));
}
```

## Build

### QNX 8 build

On a machine with a sourced QNX SDP environment:

```bash
source /path/to/qnx800/qnxsdp-env.sh
qnxidl build build/kvstore -v
```

You can also run `make -C build/kvstore` directly. QNX container setup is
documented in [SETUP.md](SETUP.md).

## YAML format

The examples are the best complete references:

- [examples/kvstore/resmgr.yaml](examples/kvstore/resmgr.yaml)
- [examples/vservo/resmgr.yaml](examples/vservo/resmgr.yaml)

A specification has these main sections:

```yaml
version: 1
name: example
mount_path: /dev/example
permissions: "0666"

runtime:
  concurrency: thread_pool
  thread_pool:
    lo_water: 1
    hi_water: 2
    increment: 1
    maximum: 4

types:
  Request:
    fields:
      - name: value
        type: int32_t

devctls:
  - name: set_value
    direction: in
    in_type: Request
```

Supported primitive types are:

```text
int8_t uint8_t int16_t uint16_t int32_t uint32_t int64_t uint64_t
float double char bool
```

The runtime, I/O, OCB, device-state, and pulse models are defined in
`src/qnxidl/schema.py`.

## Tests

```bash
uv run pytest
```

Coverage:

```bash
uv run pytest --cov=src/qnxidl --cov-report=term-missing
```

Python generation tests are intentionally separate from C compilation tests.
Set `QNXIDL_QNX_IMAGE` to the private image name to enable the real `qcc`
integration tests. A successful Python-only suite must not be reported as a
real-SDP or target-runtime verification result.

## QNX licensing and containers

The Linux container is the development host, not a QNX target system. It runs
the real QNX cross-compiler and SDK tools; generated binaries are intended to
run on QNX 8 itself, on hardware or in a QNX VM.

QNX does not publish an unrestricted SDP build image on a public registry. This
project builds a private x86 Linux image containing QNX Software Center. On the
first run, Software Center activates the named-user license and installs the
real SDP:

1. Mount a local directory at `/root/.qnx` for activation state.
2. Mount a local directory at `/opt/qnx800` for the installed SDP.
3. Run the image's interactive `qnx-init` command.
4. Reuse those same directories in later containers.

The resulting image and mounted SDK are private licensed assets and should not
be published or shared.

For the full procedure, see [SETUP.md](SETUP.md) and QNX's
[Docker image guidance](https://www.qnx.com/developers/docs/qsc/com.qnx.doc.qsc.inst_larg_org/topic/docker_create_docker_image.html).

## Project layout

```text
src/qnxidl/
├── application/
├── domain/
├── infrastructure/
├── cli.py
├── schema.py
└── verify_suite.py

examples/     Reference YAML specifications
tests/        Python and opt-in real QNX container compilation tests
```

## Limitations

- `qnxidl verify` is not implemented; it currently exits after reporting the
  selected local or remote mode.
- Nested/array schema types are not supported.
- Struct layout calculations are estimates and do not replace compilation
  with the target ABI.
- No QNX target runtime test is performed by the current Python test suite.
- Generated handler stubs must be implemented before functional deployment.
