# qnxidl Devpost Demo Script

**Target length:** 2 minutes 45 seconds

**Category:** Developer Tooling & Host Tools

**Demo thesis:** Install one tool, define one contract, and generate the QNX server plumbing and client ABI that normally have to be written and kept in sync by hand.

## Recording principles

- Keep the total runtime below Devpost's three-minute limit.
- Show that `qnxidl` 0.1.0 is installable from PyPI, then use that published CLI for the generation demo.
- Show a real QNX 8.0 guest, not only generated source or host-side tests.
- Use the `vservo` specification to demonstrate the breadth of the generator.
- Use the compiled `kvstore` artifacts for the live QNX proof.
- Never describe `qnxidl verify` as implemented or imply that the Python test run alone proves QNX compatibility.
- Do not show licensed material, activation credentials, private SDP contents, or copyrighted music.

## Pre-recorded terminal setup

Prepare a clean output directory and verify these commands before recording:

```bash
rm -rf /tmp/qnxidl-demo
mkdir -p /tmp/qnxidl-demo

/tmp/qnxidl-pypi-demo/bin/qnxidl validate examples/vservo/resmgr.yaml
/tmp/qnxidl-pypi-demo/bin/qnxidl generate examples/vservo/resmgr.yaml \
  -o /tmp/qnxidl-demo/vservo

uv run pytest -q
file build/kvstore-aarch64/kvstore_server
file build/kvstore-aarch64/kvstore_smoke
```

The expected test result is `348 passed, 2 skipped`. The two skips are acceptable when private SDP container settings are not configured, but the recording should distinguish that test result from the separate real-QNX build/runtime proof.

Prepare the QNX VM in advance:

```bash
./scripts/qnx-vm.sh start
```

In another terminal, copy the prebuilt AArch64 artifacts into the guest:

```bash
scp -P 2222 \
  -i .qnx-ssh/id_ed25519 \
  -o IdentitiesOnly=yes \
  -o StrictHostKeyChecking=no \
  -o UserKnownHostsFile=/dev/null \
  build/kvstore-aarch64/kvstore_server \
  build/kvstore-aarch64/kvstore_smoke \
  root@127.0.0.1:/tmp/
```

Leave the QNX terminal ready but idle. In the guest, use:

```sh
chmod +x /tmp/kvstore_server /tmp/kvstore_smoke
/tmp/kvstore_server &
ls -l /dev/kvstore
/tmp/kvstore_smoke
```

## Shot-by-shot script

### 0:00-0:12 — Cold open

**Visual**

Black title card for one second:

> **qnxidl**
>
> Install one tool. From YAML to a QNX 8 resource manager.

Cut to a split view:

- left: a YAML specification;
- right: QNX C code containing `__DIOTF`, `resmgr_attach`, and `devctl`.

**Narration**

> “Install qnxidl with Python, define one contract, and generate the QNX server, ABI, and client—without keeping three handwritten definitions synchronized.”

**On-screen callout**

> pip install qnxidl · server + ABI + client generated together

### 0:12-0:26 — The problem

**Visual**

Zoom into a deliberately small problem statement:

```c
#define DCMD_MOVE __DIOTF('V', 4, move_payload_t)
```

Animate three connected labels:

1. Server expects `MoveCommand`
2. Client sends `MoveAck`
3. QNX must agree on direction and payload size

**Narration**

> “This is exactly the kind of code that is repetitive, QNX-specific, and dangerous to maintain by hand. qnxidl is a published host-side tool for QNX 8.0. You describe the contract; it generates the plumbing.”

### 0:26-0:52 — One source of truth

**Visual**

Open [examples/vservo/resmgr.yaml](examples/vservo/resmgr.yaml). Highlight these regions in sequence:

- `/dev/vservo`
- thread pool from 2 to 6 workers
- blocking read, notify, and unblock support
- `control_tick` pulse every 20 ms
- the four `devctl` directions: none, in, out, and inout

Do not read every line. Use a smooth pan and concise highlights.

**Narration**

> “Here is a virtual servo service declared as YAML: its mount point, thread pool, OCB and device state, blocking I/O, a 20-millisecond control pulse, and four typed commands. One file captures both the runtime behavior and the wire contract.”

**On-screen callout**

> 4 typed devctls · thread pool · pulses · blocking I/O

### 0:52-1:14 — Validate and generate

**Visual**

Use a clean terminal with no prior output. Run:

```bash
qnxidl validate examples/vservo/resmgr.yaml
```

Pause briefly on the success output, then run:

```bash
qnxidl generate examples/vservo/resmgr.yaml \
  -o /tmp/qnxidl-demo/vservo
```

The generator's file list must be visible.

**Narration**

> “First, validation checks names, types, references, and devctl direction requirements. Then one command generates the QNX server, protocol header, resource-manager configuration, developer handler stubs, client SDK, and Makefile.”

**On-screen callout**

> One command · 11 generated/copied artifacts

### 1:14-1:38 — Show the QNX-specific payoff

**Visual**

Open `/tmp/qnxidl-demo/vservo/gen_vservo_protocol.h`. Highlight:

```c
#define DCMD_VSERVO_RESET       __DION('V', 1)
#define DCMD_VSERVO_SET_CONFIG __DIOT('V', 2, struct ServoConfig)
#define DCMD_VSERVO_GET_STATUS __DIOF('V', 3, struct ServoStatus)
#define DCMD_VSERVO_MOVE_SERVO __DIOTF('V', 4, vservo_move_servo_payload_t)
```

Then quickly switch to `vservo_client.h` and `gen_devctl.c`. Keep each file on screen for about four seconds.

**Narration**

> “The important result is not boilerplate volume. It is ABI agreement. The same types produce QNX devctl macros, server dispatch, and typed client functions. The generator chooses `__DION`, `__DIOT`, `__DIOF`, or `__DIOTF` from the declared direction, instead of asking a developer to keep four separate definitions aligned.”

**On-screen callout**

> Correct-by-construction protocol boundary

### 1:38-1:55 — Regeneration safety

**Visual**

Open the generated `handlers.c` and hold on:

```c
/* USER-EDITABLE: Implement your devctl handlers here */
```

Show a marker comment added to the file, rerun the same `generate` command, and show that the marker remains.

Use a two-column comparison if the live regeneration is slow: `before` and `after`, with the same handler checksum or marker highlighted.

**Narration**

> “Generated infrastructure stays regenerable. Developer-owned handlers are created once and preserved, so adding a command later does not erase your implementation.”

**On-screen callout**

> Regenerate plumbing, preserve business logic

### 1:55-2:26 — Prove it on real QNX 8

**Visual**

Hard cut to a split screen:

- left: the host terminal;
- right: the actual QNX 8 VM terminal.

On the host:

```bash
file build/kvstore-aarch64/kvstore_server
file build/kvstore-aarch64/kvstore_smoke
```

Pause on:

```text
ELF 64-bit ... ARM aarch64 ... interpreter /usr/lib/ldqnx-64.so.2
```

In the QNX guest, run:

```sh
/tmp/kvstore_server &
ls -l /dev/kvstore
/tmp/kvstore_smoke
```

Hold on:

```text
qnxidl kvstore devctl smoke test passed
```

If possible, capture the guest's QNX identification above the commands:

```sh
uname -a
```

**Narration**

> “Now for the proof. These are real QNX AArch64 binaries built with the QNX 8 toolchain. Inside the QNX guest, the generated server attaches at `/dev/kvstore`, and the generated typed client opens that resource and executes a devctl successfully. This is not a host emulation of QNX headers—it is the generated client and server communicating on QNX 8.”

**On-screen callout**

> Real QNX 8 target · AArch64 · generated client/server handshake

### 2:26-2:39 — Engineering quality

**Visual**

Return to the host and run:

```bash
uv run pytest -q
```

Allow the test summary to settle:

```text
348 passed, 2 skipped
```

Overlay a compact feature strip:

> validation · deterministic generation · preserved handlers · typed client SDK · real `qcc` build

**Narration**

> “The project includes 348 passing tests for validation, generation, protocol construction, client SDKs, and integration. Real C compilation is tested against the licensed QNX SDP; host tests intentionally do not pretend to replace that verification.”

### 2:39-2:45 — Close

**Visual**

Return to the title card. Add:

```text
QNX 8.0
Developer Tooling & Host Tools
github.com/TuxMo/qnxidl
```

**Narration**

> “qnxidl removes the riskiest part of QNX resource-manager development: keeping the server, ABI, and client in lockstep. Generate safely, implement what matters, and ship on QNX.”

## Recording and edit plan

### Visual style

- 16:9 at 1920×1080.
- Dark terminal theme with 18-24 pt monospaced text.
- Accent one color for successful output and another for generated QNX ABI macros.
- Use short zooms or crops; do not show tiny full-screen IDE text.
- Use a subtle split-screen divider during the host/QNX comparison.
- Keep the cursor movement intentional and hide notifications.
- Use only original or permissively licensed, low-volume background music; silence is acceptable.

### Terminal choreography

- Pre-clear each terminal before recording a command.
- Type common command prefixes off-camera or use a terminal automation step; the output matters more than real-time typing.
- Introduce one terminal output at a time.
- Add 0.5-1 second holds after important success messages.
- Do not capture private `.qnx-state`, `.qnx-sdp`, license prompts, SSH keys, or credentials.
- Stop the VM after recording with:

```bash
./scripts/qnx-vm.sh stop
```

### Edit overlays

Use at most one callout at a time:

1. `One contract, four generated QNX layers`
2. `Direction → QNX devctl macro`
3. `Regenerable plumbing, preserved implementation`
4. `Real QNX 8 target`

### Final QA checklist

- Runtime is below 3:00.
- Audio says “QNX 8.0” clearly.
- The screen proves repository, generated source, real QNX binary format, mounted `/dev/kvstore`, and successful devctl.
- No claim is made that `qnxidl verify` is complete.
- No host-only success is described as target-runtime verification.
- The `vservo` example is described as generated capability, not as a functioning servo application.
- YouTube upload is public and uses a title such as:

  `qnxidl — From YAML to a Running QNX 8 Resource Manager`

## Devpost alignment

The final recording deliberately maps to the judging criteria:

- **Technological Implementation:** real generated C, QNX-specific devctl macros, `qcc` AArch64 binaries, and a target guest handshake.
- **Design:** coherent CLI flow—validate, generate, implement, build, and exercise—with preservation of developer code.
- **Potential Impact:** reduces a repetitive, error-prone boundary in drivers and device services that QNX developers build.
- **Innovation & AI Creativity:** a declarative resource-manager IDL turns runtime and protocol details into one maintainable contract.
