"""
QNX primitives and helper utilities for advanced features.
Provides implementations for pulse_attach, io_unblock, iofunc_notify.
"""

from dataclasses import dataclass


@dataclass
class PulseHelper:
    """Helper for pulse_attach() setup."""

    pulse_code: int
    priority: int = 10

    def emit_code(self) -> str:
        """Generate C code for pulse_attach()."""
        return f"""pulse_attach(dpp, MSG_INFO_PULSE, {self.pulse_code}, NULL);"""


@dataclass
class IOUnblockHelper:
    """Helper for io_unblock() handling."""

    wait_queue_name: str

    def emit_code(self) -> str:
        """Generate C code for io_unblock setup."""
        return f"""
#define {self.wait_queue_name.upper()}_MAX 32
struct _queue {{{self.wait_queue_name}}}[{self.wait_queue_name.upper()}_MAX];
int {self.wait_queue_name}_count = 0;
"""


@dataclass
class NotifyHelper:
    """Helper for iofunc_notify() poll/select support."""

    event_name: str
    flags: int = 1

    def emit_code(self) -> str:
        """Generate C code for iofunc_notify setup."""
        return f"""iofunc_notify(ctp, action, event, ocb);"""


def render_pulse_attach_integration(pulse_names: list[str]) -> str:
    """Render pulse_attach() calls for all configured pulses."""
    if not pulse_names:
        return ""

    code_lines = ["/* Attach pulses */"]
    for idx, name in enumerate(pulse_names):
        code_lines.append(
            f"pulse_attach(dpp, MSG_INFO_PULSE, {idx}, NULL); "
            f"/* {name} */"
        )

    return "\n  ".join(code_lines)


def render_io_unblock_helpers(has_read_queue: bool = False) -> str:
    """Generate helper structures for I/O blocking."""
    if not has_read_queue:
        return ""

    return """
/* Read blocking support */
#define READ_QUEUE_MAX 32
struct {
  int rcvid;
  int nbytes;
} read_queue[READ_QUEUE_MAX];
int read_queue_count = 0;
"""


def render_notify_support() -> str:
    """Generate poll/select support via iofunc_notify()."""
    return """
/* Poll/select support */
static int notify_count = 0;

int handle_notify(resmgr_context_t *ctp, int action,
                  struct sigevent *event, void *handle) {
  if (action == _NOTIFY_ACTION_POLL) {
    return 0;
  }
  return 0;
}
"""
