# qnxidl Setup & Environment

## Environment Setup Complete ✅

### Installation
1. **uv** (Python package manager) - Installed
2. **Python 3.11.18** - Configured
3. **Dependencies** - Installed via uv:
   - `typer` - CLI framework
   - `pyyaml` - YAML parsing
   - `pydantic` - Schema validation
   - `jinja2` - Code generation templates
   - `pytest` - Testing framework
   - `pytest-cov` - Coverage reporting

### Project Structure
```
qnxidl/
├── src/qnxidl/          # Main Python package
│   ├── __init__.py          # Package entry point
│   ├── cli.py               # CLI commands (typer-based)
│   ├── schema.py            # Pydantic models for resmgr.yaml
│   └── validator.py         # Semantic validation logic
├── tests/
│   └── test_schema.py  # 29 schema validation tests ✅
├── examples/
│   ├── vservo/              # Virtual servo RM example
│   │   └── resmgr.yaml      # Complete vservo specification
│   └── kvstore/             # Key-value store example
│       └── resmgr.yaml      # Complete kvstore specification
├── pyproject.toml           # Project config (uv managed)
├── uv.lock                  # Dependency lock file
└── README.md                # Main documentation
```

##  Completion Summary ✅

### Schema & Validation (COMPLETE)
- ✅ `ResmgrSpec` Pydantic model with full validation
- ✅ 29 comprehensive unit tests passing
- ✅ Support for all required fields:
  - Runtime configuration (single-threaded, thread_pool)
  - Per-open context blocks (OCB)
  - Global device state
  - I/O configuration (read/write modes)
  - Periodic pulses/timers
  - Custom struct types
  - devctl commands (none/in/out/inout)
- ✅ Semantic validation:
  - C identifier validation for names
  - Reserved C keyword detection
  - Type reference checking
  - Duplicate detection (devctls, pulses)
  - Concurrency mode validation

### CLI Commands (WORKING)
```bash
# Validate a specification
uv run qnxidl validate examples/vservo/resmgr.yaml
# Output: ✓ examples/vservo/resmgr.yaml: Valid resource manager specification

# Generate scaffolding (+)
uv run qnxidl generate examples/vservo/resmgr.yaml -o ./vservo-resmgr

# Build with qcc (+)
uv run qnxidl build

# Run QEMU verification (+)
uv run qnxidl verify
```

### Example Specifications
1. **vservo** (`examples/vservo/resmgr.yaml`) - Complete virtual PWM servo:
   - Thread-pool concurrency (2-6 workers)
   - Per-client context (client_id, nonblock_reads)
   - Global device state (target angle, current angle, enabled)
   - Blocking queue read with notification support
   - 4 devctl commands (reset, set_config, get_status, move_servo)
   - Periodic 50Hz control loop via pulse_attach()

2. **kvstore** (`examples/kvstore/resmgr.yaml`) - Simple key-value store:
   - Thread-pool concurrency (1-4 workers)
   - Immediate read mode
   - 1 inout devctl command

## QNX SDP 8.0 Status

⚠️ **TODO for  Completion:**
- [ ] Verify QNX SDP 8.0 is installed on your Mac
- [ ] Source `qnx-setup-env.sh` / `qnxsdp-env.sh` to get `qcc`
- [ ] Confirm QEMU image is available for x86_64 and/or aarch64

If not installed, check:
```bash
# Look for QNX installation
ls /opt/qnx*  # Linux-style
find ~/Downloads -name "*qnx*" -o -name "*SDP*"
```

## Running Tests

```bash
# All tests (29 tests, ~100ms)
uv run pytest tests/ -v

# Single test class
uv run pytest tests/test_schema.py::TestResmgrSpec -v

# With coverage
uv run pytest tests/ --cov=src/qnxidl --cov-report=html
```

## Next Steps ( → )

**:** Enhanced schema validation and IR (Intermediate Representation)
- Build an IR from ResmgrSpec that computes struct layouts
- Pre-compute devctl command IDs and direction macros
- Validate ABI safety (struct alignment, union payloads for inout)

**:** Code generation templates
- Jinja2 templates for `gen_protocol.h`, `gen_devctl.c`
- Typed client SDK (`vservo_client.h`, `vservo_client.c`)
- Automated CLI tool generation

## Development Workflow

```bash
# Activate venv (optional, uv handles it)
source .venv/bin/activate

# Install in editable mode (already done)
uv pip install -e .

# Run CLI
uv run qnxidl --help
qnxidl validate examples/vservo/resmgr.yaml  # After uv run prefix

# Watch tests during development
uv run pytest tests/ -v --tb=short -x  # Stop on first failure
```

---

**Status:**  ✅ Complete. Ready for  (Intermediate Representation & IR Generator)
