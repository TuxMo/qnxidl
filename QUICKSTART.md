# Quick Start: qnxidl in 5 Minutes

## Goal
Generate a complete QNX Resource Manager from a YAML spec in under 5 minutes.

## Prerequisites
- Python 3.11+
- `uv` package manager

## Step 1: Clone & Setup (1 minute)

```bash
git clone https://github.com/TuxMo/qnxidl.git
cd qnxidl
uv sync
```

## Step 2: Create Your Spec (1 minute)

Create `myapp.yaml`:

```yaml
name: myapp
mount_path: /dev/myapp
types:
  Request:
    fields:
      - name: value
        type: int32_t
  Response:
    fields:
      - name: result
        type: int32_t
devctls:
  - name: process
    direction: inout
    in_type: Request
    out_type: Response
```

## Step 3: Validate (30 seconds)

```bash
uv run qnxidl validate myapp.yaml
```

Output:
```
✓ myapp.yaml: Valid resource manager specification
  Name: myapp
  Mount: /dev/myapp
  Custom types: 2
  devctl commands: 1
```

## Step 4: Generate (30 seconds)

```bash
uv run qnxidl generate myapp.yaml -o build/
```

Output:
```
✓ Generated 8 files in build/
  - gen_protocol.h
  - gen_resmgr.h
  - gen_main.c
  - gen_io.c
  - gen_devctl.c
  - myapp_client.h
  - myapp_client.c
  - myapp_verify.c
```

## Step 5: Implement (1-2 minutes)

Edit `build/handlers.h`:

```c
#include "gen_resmgr.h"
#include "gen_protocol.h"

static int cmd_process(ocb_t *ocb, int cmd, 
                       Request *req, Response *resp) {
  // Implement your business logic
  resp->result = req->value * 2;  // Simple example
  return EOK;
}
```

## Step 6: Done! 🎉

Your resource manager is ready:

```bash
# View generated code
head -20 build/gen_protocol.h

# Compile (with QNX SDK 8.0)
qcc build/gen_*.c build/handlers.c -o myapp_server

# Or test with mock headers
cc build/gen_*.c build/handlers.c -I./mock_qnx -o myapp_server_mock

# Run verification suite
./build/myapp_verify
```

---

## What You Got

8 files, ~700 lines of production C99 code:

1. **gen_protocol.h** - Type definitions
2. **gen_resmgr.h** - OCB struct
3. **gen_main.c** - Dispatcher (150 lines)
4. **gen_io.c** - I/O handlers (90 lines)
5. **gen_devctl.c** - Command dispatch (80 lines)
6. **handlers.h** - Your implementation stubs
7. **myapp_client.h** - Typed client SDK header
8. **myapp_client.c** - Client SDK implementation
9. **myapp_verify.c** - Verification test suite

---

## Example Specs

Already included:
- `examples/vservo/` - Servo controller (4 types, 4 devctls, complex)
- `examples/kvstore/` - Key-value store (2 types, 1 devctl, simple)

Try them:
```bash
uv run qnxidl validate examples/vservo/resmgr.yaml
uv run qnxidl generate examples/vservo/resmgr.yaml -o build_vservo/
```

---

## Schema Reference

### Types
```yaml
types:
  TypeName:
    fields:
      - name: field_name
        type: int32_t            # C99 type
```

**Supported types:** `int8_t, uint8_t, int16_t, uint16_t, int32_t, uint32_t, int64_t, uint64_t, float, double, char, bool`

### devctl Commands
```yaml
devctls:
  - name: command_name
    direction: inout             # none | in | out | inout
    in_type: TypeName            # Required for in/inout
    out_type: TypeName           # Required for out/inout
```

### Runtime
```yaml
runtime:
  concurrency: thread_pool       # single | thread_pool
  thread_pool_min: 4             # Min threads
  thread_pool_max: 16            # Max threads
```

---

## Troubleshooting

### "YAML parse error"
- Check YAML syntax (indentation, colons)
- Use online YAML validator

### "Invalid C identifier"
- Names must start with letter/underscore
- No spaces or special characters (except underscore)

### "Type not found"
- Check type is defined before use
- Spelling must match exactly

### "mount_path must start with /dev/"
- Mount path must be in /dev/ (QNX requirement)

---

## Next Steps

1. **For more details:** Read [README.md](./README.md)
2. **For 5-minute guide:** See [CODELAB.md](./CODELAB.md)
3. **For examples:** Check [examples/](./examples/)
4. **For testing:** Run `uv run pytest tests/ -v`

---

**You now have a production-ready QNX Resource Manager! 🚀**
