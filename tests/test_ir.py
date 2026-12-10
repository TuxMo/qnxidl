"""
Tests for Intermediate Representation (IR) layer ().
Tests IR generation from ResmgrSpec and computed properties.
"""

import pytest

from qnxidl.ir import (
    DevCtlInfo,
    FieldInfo,
    TypeInfo,
    build_ir,
    compute_struct_size,
    type_size_estimate,
)
from qnxidl.schema import DevCtlCommand, PulseConfig, ResmgrSpec


class TestTypeSizeEstimate:
    """Tests for C type size estimation."""

    def test_integer_types(self):
        """Integer type sizes."""
        assert type_size_estimate("int8_t") == 1
        assert type_size_estimate("uint8_t") == 1
        assert type_size_estimate("int16_t") == 2
        assert type_size_estimate("uint16_t") == 2
        assert type_size_estimate("int32_t") == 4
        assert type_size_estimate("uint32_t") == 4
        assert type_size_estimate("int64_t") == 8
        assert type_size_estimate("uint64_t") == 8

    def test_float_types(self):
        """Floating-point type sizes."""
        assert type_size_estimate("float") == 4
        assert type_size_estimate("double") == 8

    def test_char_and_bool(self):
        """Char and bool types."""
        assert type_size_estimate("char") == 1
        assert type_size_estimate("bool") == 1

    def test_unknown_type_defaults_to_4(self):
        """Unknown types default to 4 bytes."""
        assert type_size_estimate("unknown_type") == 4


class TestComputeStructSize:
    """Tests for struct size computation."""

    def test_single_field_struct(self):
        """Struct with single field."""
        fields = [{"name": "value", "type": "uint32_t"}]
        size = compute_struct_size(fields)
        assert size == 4

    def test_multiple_fields(self):
        """Struct with multiple fields."""
        fields = [
            {"name": "a", "type": "uint32_t"},  # 4 bytes
            {"name": "b", "type": "uint16_t"},  # 2 bytes
            {"name": "c", "type": "uint8_t"},  # 1 byte
        ]
        size = compute_struct_size(fields)
        assert size == 7  # 4 + 2 + 1

    def test_mixed_types(self):
        """Struct with mixed types."""
        fields = [
            {"name": "x", "type": "int32_t"},
            {"name": "y", "type": "int32_t"},
            {"name": "enabled", "type": "bool"},
        ]
        size = compute_struct_size(fields)
        assert size == 9  # 4 + 4 + 1


class TestIRGeneration:
    """Tests for IR generation from ResmgrSpec."""

    def test_minimal_spec_ir(self):
        """IR for minimal specification."""
        spec = ResmgrSpec(name="test", mount_path="/dev/test")
        ir = build_ir(spec)

        assert ir.name == "test"
        assert ir.mount_path == "/dev/test"
        assert ir.permissions == "0666"
        assert ir.concurrency == "thread_pool"
        assert len(ir.custom_types) == 0
        assert len(ir.devctls) == 0
        assert len(ir.pulse_names) == 0

    def test_vservo_ir_generation(self):
        """IR generation for vservo specification."""
        spec = ResmgrSpec(
            name="vservo",
            mount_path="/dev/vservo",
            permissions="0666",
            runtime__concurrency="thread_pool",
            types={
                "ServoConfig": {
                    "fields": [
                        {"name": "min_angle_mdeg", "type": "int32_t"},
                        {"name": "max_angle_mdeg", "type": "int32_t"},
                        {"name": "slew_rate_mdeg_per_s", "type": "uint32_t"},
                    ],
                },
                "ServoStatus": {
                    "fields": [
                        {"name": "target_angle_mdeg", "type": "int32_t"},
                        {"name": "current_angle_mdeg", "type": "int32_t"},
                        {"name": "fault_flags", "type": "uint32_t"},
                    ],
                },
                "MoveCommand": {
                    "fields": [
                        {"name": "angle_mdeg", "type": "int32_t"},
                    ],
                },
                "MoveAck": {
                    "fields": [
                        {"name": "clamped_angle_mdeg", "type": "int32_t"},
                        {"name": "eta_ms", "type": "uint32_t"},
                    ],
                },
            },
            devctls=[
                DevCtlCommand(name="reset", direction="none"),
                DevCtlCommand(name="set_config", direction="in", in_type="ServoConfig"),
                DevCtlCommand(
                    name="get_status", direction="out", out_type="ServoStatus"
                ),
                DevCtlCommand(
                    name="move_servo",
                    direction="inout",
                    in_type="MoveCommand",
                    out_type="MoveAck",
                ),
            ],
            pulses=[PulseConfig(name="control_tick", period_ms=20)],
        )

        ir = build_ir(spec)

        assert ir.name == "vservo"
        assert len(ir.custom_types) == 4
        assert len(ir.devctls) == 4
        assert len(ir.pulse_names) == 1
        assert ir.pulse_names[0] == "control_tick"

    def test_custom_types_in_ir(self):
        """Custom types are properly converted in IR."""
        spec = ResmgrSpec(
            name="test",
            mount_path="/dev/test",
            types={
                "Config": {
                    "fields": [
                        {"name": "enabled", "type": "bool"},
                        {"name": "count", "type": "uint32_t"},
                    ],
                },
            },
        )

        ir = build_ir(spec)

        assert "Config" in ir.custom_types
        config_type = ir.custom_types["Config"]
        assert config_type.name == "Config"
        assert len(config_type.fields) == 2
        assert config_type.size_estimate == 5  # 1 + 4

    def test_devctl_command_ids(self):
        """devctl commands get sequential IDs."""
        spec = ResmgrSpec(
            name="test",
            mount_path="/dev/test",
            devctls=[
                DevCtlCommand(name="cmd0", direction="none"),
                DevCtlCommand(name="cmd1", direction="none"),
                DevCtlCommand(name="cmd2", direction="none"),
            ],
        )

        ir = build_ir(spec)

        assert len(ir.devctls) == 3
        assert ir.devctls[0].cmd_id == 0
        assert ir.devctls[1].cmd_id == 1
        assert ir.devctls[2].cmd_id == 2

    def test_devctl_direction_handling(self):
        """devctl direction is properly recorded in IR."""
        spec = ResmgrSpec(
            name="test",
            mount_path="/dev/test",
            types={
                "In": {"fields": [{"name": "x", "type": "int32_t"}]},
                "Out": {"fields": [{"name": "y", "type": "int32_t"}]},
            },
            devctls=[
                DevCtlCommand(name="none_cmd", direction="none"),
                DevCtlCommand(name="in_cmd", direction="in", in_type="In"),
                DevCtlCommand(name="out_cmd", direction="out", out_type="Out"),
                DevCtlCommand(
                    name="inout_cmd", direction="inout", in_type="In", out_type="Out"
                ),
            ],
        )

        ir = build_ir(spec)

        assert ir.devctls[0].direction == "none"
        assert ir.devctls[0].in_size == 0
        assert ir.devctls[0].out_size == 0

        assert ir.devctls[1].direction == "in"
        assert ir.devctls[1].in_size == 4
        assert ir.devctls[1].out_size == 0

        assert ir.devctls[2].direction == "out"
        assert ir.devctls[2].in_size == 0
        assert ir.devctls[2].out_size == 4

        assert ir.devctls[3].direction == "inout"
        assert ir.devctls[3].in_size == 4
        assert ir.devctls[3].out_size == 4

    def test_io_capabilities_in_ir(self):
        """I/O capabilities are detected in IR."""
        from qnxidl.schema import IOConfig, RuntimeConfig

        spec = ResmgrSpec(
            name="test",
            mount_path="/dev/test",
            io=IOConfig(
                read={
                    "mode": "blocking_queue",
                    "support_notify": True,
                    "support_unblock": True,
                }
            ),
            runtime=RuntimeConfig(concurrency="thread_pool"),
        )

        ir = build_ir(spec)

        assert ir.has_blocking_read is True
        assert ir.has_notify is True
        assert ir.has_unblock is True

    def test_io_immediate_mode(self):
        """Immediate read mode sets correct flags."""
        from qnxidl.schema import IOConfig

        spec = ResmgrSpec(
            name="test",
            mount_path="/dev/test",
            io=IOConfig(read={"mode": "immediate"}),
        )

        ir = build_ir(spec)

        assert ir.has_blocking_read is False

    def test_no_io_configured(self):
        """No I/O configuration results in defaults."""
        spec = ResmgrSpec(name="test", mount_path="/dev/test")
        ir = build_ir(spec)

        assert ir.has_blocking_read is False
        assert ir.has_notify is False
        assert ir.has_unblock is False

    def test_concurrency_modes_in_ir(self):
        """Concurrency mode is preserved in IR."""
        from qnxidl.schema import RuntimeConfig

        for mode in ["single", "thread_pool"]:
            spec = ResmgrSpec(
                name="test",
                mount_path="/dev/test",
                runtime=RuntimeConfig(concurrency=mode),
            )
            ir = build_ir(spec)
            assert ir.concurrency == mode

    def test_multiple_pulses_in_ir(self):
        """Multiple pulses are recorded in IR."""
        spec = ResmgrSpec(
            name="test",
            mount_path="/dev/test",
            pulses=[
                PulseConfig(name="tick_fast", period_ms=10),
                PulseConfig(name="tick_slow", period_ms=100),
                PulseConfig(name="watchdog", period_ms=1000),
            ],
        )

        ir = build_ir(spec)

        assert len(ir.pulse_names) == 3
        assert ir.pulse_names == ["tick_fast", "tick_slow", "watchdog"]


class TestFieldInfo:
    """Tests for FieldInfo dataclass."""

    def test_field_info_creation(self):
        """Create field info."""
        field = FieldInfo(name="value", ctype="uint32_t", offset=0)
        assert field.name == "value"
        assert field.ctype == "uint32_t"
        assert field.offset == 0


class TestTypeInfo:
    """Tests for TypeInfo dataclass."""

    def test_type_info_creation(self):
        """Create type info."""
        fields = [FieldInfo(name="x", ctype="int32_t", offset=0)]
        type_info = TypeInfo(name="Point", fields=fields, size_estimate=4)
        assert type_info.name == "Point"
        assert len(type_info.fields) == 1


class TestDevCtlInfo:
    """Tests for DevCtlInfo dataclass."""

    def test_devctl_info_creation(self):
        """Create devctl info."""
        devctl = DevCtlInfo(
            name="reset",
            cmd_id=0,
            direction="none",
            in_type=None,
            out_type=None,
            in_size=0,
            out_size=0,
        )
        assert devctl.name == "reset"
        assert devctl.cmd_id == 0
        assert devctl.direction == "none"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
