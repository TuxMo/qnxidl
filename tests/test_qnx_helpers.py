"""
Tests for QNX primitives and advanced features (+).
Tests pulse_attach, io_unblock, iofunc_notify helpers.
"""

import pytest

from qnxidl.qnx_helpers import (
    IOUnblockHelper,
    NotifyHelper,
    PulseHelper,
    render_io_unblock_helpers,
    render_notify_support,
    render_pulse_attach_integration,
)


class TestPulseHelper:
    """Tests for pulse attachment helpers."""

    def test_pulse_helper_creation(self):
        """Create PulseHelper with valid parameters."""
        helper = PulseHelper(pulse_code=1, priority=10)
        assert helper.pulse_code == 1
        assert helper.priority == 10

    def test_pulse_helper_emit_code(self):
        """Generate pulse_attach() code."""
        helper = PulseHelper(pulse_code=5)
        code = helper.emit_code()
        assert "pulse_attach" in code
        assert "5" in code

    def test_multiple_pulses(self):
        """Create multiple pulse helpers."""
        pulses = [PulseHelper(pulse_code=i) for i in range(3)]
        assert len(pulses) == 3
        for i, p in enumerate(pulses):
            assert p.pulse_code == i


class TestIOUnblockHelper:
    """Tests for I/O unblocking helpers."""

    def test_io_unblock_helper_creation(self):
        """Create IOUnblockHelper."""
        helper = IOUnblockHelper(wait_queue_name="read_queue")
        assert helper.wait_queue_name == "read_queue"

    def test_io_unblock_emit_code(self):
        """Generate io_unblock queue setup code."""
        helper = IOUnblockHelper(wait_queue_name="read_q")
        code = helper.emit_code()
        assert "read_q" in code or "READ_Q" in code

    def test_wait_queue_macro_uppercase(self):
        """Queue macro names are uppercase."""
        helper = IOUnblockHelper(wait_queue_name="write_queue")
        code = helper.emit_code()
        assert "WRITE_QUEUE_MAX" in code


class TestNotifyHelper:
    """Tests for poll/select support."""

    def test_notify_helper_creation(self):
        """Create NotifyHelper."""
        helper = NotifyHelper(event_name="select_event")
        assert helper.event_name == "select_event"

    def test_notify_helper_emit_code(self):
        """Generate iofunc_notify() support code."""
        helper = NotifyHelper(event_name="poll")
        code = helper.emit_code()
        assert "iofunc_notify" in code

    def test_notify_flags_default(self):
        """NotifyHelper has default flags."""
        helper = NotifyHelper(event_name="event")
        assert helper.flags == 1


class TestRenderFunctions:
    """Tests for top-level render functions."""

    def test_render_pulse_attach_no_pulses(self):
        """Empty pulse list returns empty string."""
        code = render_pulse_attach_integration([])
        assert code == ""

    def test_render_pulse_attach_single(self):
        """Render single pulse attachment."""
        code = render_pulse_attach_integration(["control_tick"])
        assert "pulse_attach" in code
        assert "control_tick" in code

    def test_render_pulse_attach_multiple(self):
        """Render multiple pulse attachments."""
        code = render_pulse_attach_integration(["tick1", "tick2", "tick3"])
        assert code.count("pulse_attach") == 3

    def test_render_io_unblock_helpers_disabled(self):
        """I/O unblock helpers return empty when disabled."""
        code = render_io_unblock_helpers(has_read_queue=False)
        assert code == ""

    def test_render_io_unblock_helpers_enabled(self):
        """I/O unblock helpers generate code when enabled."""
        code = render_io_unblock_helpers(has_read_queue=True)
        assert "read_queue" in code or "READ" in code

    def test_render_notify_support(self):
        """Generate poll/select support code."""
        code = render_notify_support()
        assert "notify" in code.lower() or "poll" in code.lower()
        assert len(code) > 10


class TestQNXHelperIntegration:
    """Integration tests combining multiple helpers."""

    def test_all_helpers_together(self):
        """Create and use all helper types together."""
        pulse = PulseHelper(pulse_code=0)
        unblock = IOUnblockHelper(wait_queue_name="queue")
        notify = NotifyHelper(event_name="event")

        pulse_code = pulse.emit_code()
        unblock_code = unblock.emit_code()
        notify_code = notify.emit_code()

        assert len(pulse_code) > 0
        assert len(unblock_code) > 0
        assert len(notify_code) > 0

    def test_pulse_and_unblock_coherence(self):
        """Pulse and unblock helpers work coherently."""
        pulses = render_pulse_attach_integration(["tick1", "tick2"])
        unblock = render_io_unblock_helpers(has_read_queue=True)

        assert "pulse_attach" in pulses
        assert "read_queue" in unblock or "READ" in unblock


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
