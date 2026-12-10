"""
Test suite for schema validation and basic CLI operations ().
Following test-driven development approach.
"""

import pytest
from pydantic import ValidationError

from qnxidl.schema import (
    CustomType,
    DevCtlCommand,
    IOConfig,
    OCBField,
    PulseConfig,
    ResmgrSpec,
    RuntimeConfig,
)
from qnxidl.validator import validate_spec


class TestRuntimeConfig:
    """Tests for RuntimeConfig."""

    def test_default_config(self):
        """Default runtime should use thread_pool."""
        config = RuntimeConfig()
        assert config.concurrency == "thread_pool"
        assert config.daemonize is False

    def test_single_concurrency(self):
        """Single-threaded concurrency mode."""
        config = RuntimeConfig(concurrency="single")
        assert config.concurrency == "single"

    def test_thread_pool_requires_params(self):
        """thread_pool concurrency requires pool parameters."""
        with pytest.raises(ValidationError) as exc_info:
            RuntimeConfig(
                concurrency="thread_pool",
                thread_pool={
                    "lo_water": 2,
                    "hi_water": 4,
                },  # missing increment, maximum
            )
        assert "thread_pool config missing keys" in str(exc_info.value)

    def test_thread_pool_complete_params(self):
        """thread_pool with all required parameters."""
        config = RuntimeConfig(
            concurrency="thread_pool",
            thread_pool={
                "lo_water": 2,
                "hi_water": 4,
                "increment": 1,
                "maximum": 6,
            },
        )
        assert config.thread_pool["lo_water"] == 2


class TestOCBField:
    """Tests for OCB field definitions."""

    def test_valid_identifier(self):
        """Valid C identifiers should pass."""
        field = OCBField(name="client_id", type="uint32_t")
        assert field.name == "client_id"

    def test_invalid_identifier_leading_number(self):
        """Identifiers cannot start with numbers."""
        with pytest.raises(ValidationError):
            OCBField(name="123field", type="uint32_t")

    def test_invalid_identifier_special_chars(self):
        """Identifiers cannot contain special characters."""
        with pytest.raises(ValidationError):
            OCBField(name="field-name", type="uint32_t")

    def test_reserved_keyword(self):
        """Reserved C keywords should be rejected."""
        with pytest.raises(ValidationError):
            OCBField(name="_Pragma", type="uint32_t")


class TestDevCtlCommand:
    """Tests for devctl command specifications."""

    def test_none_direction(self):
        """__DION direction (no data)."""
        cmd = DevCtlCommand(name="reset", direction="none")
        assert cmd.in_type is None
        assert cmd.out_type is None

    def test_in_direction_requires_in_type(self):
        """__DIOT direction requires in_type."""
        with pytest.raises(ValidationError) as exc_info:
            DevCtlCommand(name="set_config", direction="in")
        assert "in_type" in str(exc_info.value)

    def test_out_direction_requires_out_type(self):
        """__DIOF direction requires out_type."""
        with pytest.raises(ValidationError) as exc_info:
            DevCtlCommand(name="get_status", direction="out")
        assert "out_type" in str(exc_info.value)

    def test_inout_direction_requires_both(self):
        """__DIOTF direction requires both in_type and out_type."""
        with pytest.raises(ValidationError) as exc_info:
            DevCtlCommand(name="move", direction="inout", in_type="MoveCmd")
        assert "in_type" in str(exc_info.value) or "out_type" in str(exc_info.value)

    def test_valid_inout_direction(self):
        """Valid __DIOTF command with both types."""
        cmd = DevCtlCommand(
            name="move_servo",
            direction="inout",
            in_type="MoveCommand",
            out_type="MoveAck",
        )
        assert cmd.direction == "inout"
        assert cmd.in_type == "MoveCommand"
        assert cmd.out_type == "MoveAck"

    def test_none_direction_rejects_types(self):
        """__DION cannot have types."""
        with pytest.raises(ValidationError):
            DevCtlCommand(name="reset", direction="none", in_type="SomeType")


class TestCustomType:
    """Tests for custom struct types."""

    def test_simple_type_definition(self):
        """Define a simple struct type."""
        type_def = CustomType(
            name="ServoConfig",
            fields=[
                OCBField(name="min_angle_mdeg", type="int32_t"),
                OCBField(name="max_angle_mdeg", type="int32_t"),
            ],
        )
        assert type_def.name == "ServoConfig"
        assert len(type_def.fields) == 2


class TestIOConfig:
    """Tests for I/O configuration."""

    def test_default_io_config(self):
        """Default I/O should be empty."""
        config = IOConfig()
        assert config.read is None
        assert config.write is None

    def test_valid_read_modes(self):
        """Valid read modes."""
        for mode in ["none", "immediate", "blocking_queue"]:
            config = IOConfig(read={"mode": mode})
            assert config.read["mode"] == mode

    def test_invalid_read_mode(self):
        """Invalid read mode should be rejected."""
        with pytest.raises(ValidationError):
            IOConfig(read={"mode": "invalid_mode"})


class TestResmgrSpec:
    """Tests for complete resource manager specification."""

    def test_minimal_valid_spec(self):
        """Minimal valid specification."""
        spec = ResmgrSpec(
            name="minimal",
            mount_path="/dev/minimal",
        )
        assert spec.name == "minimal"
        assert spec.mount_path == "/dev/minimal"

    def test_vservo_spec(self):
        """Example vservo resource manager specification."""
        spec = ResmgrSpec(
            name="vservo",
            mount_path="/dev/vservo",
            permissions="0666",
            description="Virtual PWM servo controller",
            runtime=RuntimeConfig(concurrency="thread_pool"),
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
            pulses=[
                PulseConfig(name="control_tick", period_ms=20),
            ],
        )
        assert spec.name == "vservo"
        assert len(spec.types) == 4
        assert len(spec.devctls) == 4
        assert len(spec.pulses) == 1

    def test_invalid_name_reserved_keyword(self):
        """Name cannot be a C keyword."""
        with pytest.raises(ValidationError):
            ResmgrSpec(name="int", mount_path="/dev/int")

    def test_invalid_name_special_chars(self):
        """Name must be valid C identifier."""
        with pytest.raises(ValidationError):
            ResmgrSpec(name="my-device", mount_path="/dev/my-device")

    def test_mount_path_must_start_with_dev(self):
        """Mount path must start with /dev/."""
        with pytest.raises(ValidationError):
            ResmgrSpec(name="test", mount_path="/sys/test")

    def test_devctl_references_undefined_type(self):
        """devctl cannot reference undefined types."""
        with pytest.raises(ValidationError) as exc_info:
            ResmgrSpec(
                name="bad",
                mount_path="/dev/bad",
                devctls=[
                    DevCtlCommand(
                        name="cmd",
                        direction="in",
                        in_type="UndefinedType",
                    ),
                ],
            )
        assert "not defined in types" in str(exc_info.value)

    def test_blocking_queue_requires_thread_pool(self):
        """blocking_queue read mode requires thread_pool concurrency."""
        with pytest.raises(ValidationError) as exc_info:
            ResmgrSpec(
                name="bad",
                mount_path="/dev/bad",
                runtime=RuntimeConfig(concurrency="single"),
                io=IOConfig(read={"mode": "blocking_queue"}),
            )
        assert "thread_pool" in str(exc_info.value)


class TestValidator:
    """Tests for semantic validation beyond schema."""

    def test_no_duplicate_devctl_names(self):
        """Duplicates in devctl commands should be caught."""
        spec = ResmgrSpec(
            name="test",
            mount_path="/dev/test",
            devctls=[
                DevCtlCommand(name="cmd1", direction="none"),
                DevCtlCommand(name="cmd1", direction="none"),  # duplicate
            ],
        )
        with pytest.raises(ValueError) as exc_info:
            validate_spec(spec)
        assert "Duplicate devctl command names" in str(exc_info.value)

    def test_no_duplicate_pulse_names(self):
        """Duplicates in pulses should be caught."""
        spec = ResmgrSpec(
            name="test",
            mount_path="/dev/test",
            pulses=[
                PulseConfig(name="tick", period_ms=10),
                PulseConfig(name="tick", period_ms=20),  # duplicate
            ],
        )
        with pytest.raises(ValueError) as exc_info:
            validate_spec(spec)
        assert "Duplicate pulse names" in str(exc_info.value)

    def test_too_many_devctls(self):
        """Too many devctl commands should be rejected."""
        cmds = [DevCtlCommand(name=f"cmd{i}", direction="none") for i in range(101)]
        spec = ResmgrSpec(
            name="test",
            mount_path="/dev/test",
            devctls=cmds,
        )
        with pytest.raises(ValueError) as exc_info:
            validate_spec(spec)
        assert "Too many devctl commands" in str(exc_info.value)

    def test_valid_spec_passes(self):
        """Valid spec should pass all validation."""
        spec = ResmgrSpec(
            name="good",
            mount_path="/dev/good",
            devctls=[DevCtlCommand(name="reset", direction="none")],
        )
        validate_spec(spec)  # Should not raise


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
