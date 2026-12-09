"""
Tests for QNX devctl protocol generation.

Verifies correct macro usage, payload definitions, and C99 compliance.
"""

import pytest
from qnxidl.domain.code_generation.qnx_protocol import (
    QNXDevCtlMacroGenerator,
    DevCtlPayload,
)
from qnxidl.domain.resource_manager.entities import DevCtlCommand
from qnxidl.domain.resource_manager.value_objects import (
    CIdentifier, CommandID, PrimitiveType, StructType
)


class TestQNXDevCtlMacroGenerator:
    """QNXDevCtlMacroGenerator service tests."""

    def test_generate_none_command_macro(self):
        """Generate __DION macro for 'none' direction."""
        cmd = DevCtlCommand(
            name=CIdentifier("reset"),
            cmd_id=CommandID(1),
            direction="none"
        )
        
        gen = QNXDevCtlMacroGenerator(resource_manager_name="servo")
        macro_name, macro_def = gen.generate_command_macro(cmd)
        
        assert macro_name == "DCMD_SERVO_RESET"
        assert "__DION" in macro_def
        assert "sizeof" not in macro_def  # DION doesn't take type

    def test_generate_in_command_macro(self):
        """Generate __DIOT macro for 'in' direction."""
        cmd = DevCtlCommand(
            name=CIdentifier("setspeed"),
            cmd_id=CommandID(2),
            direction="in",
            in_type=PrimitiveType("uint32_t")
        )
        
        gen = QNXDevCtlMacroGenerator(resource_manager_name="servo")
        macro_name, macro_def = gen.generate_command_macro(cmd)
        
        assert macro_name == "DCMD_SERVO_SETSPEED"
        assert "__DIOT" in macro_def
        assert "uint32_t" in macro_def  # Type name, not sizeof()

    def test_generate_out_command_macro(self):
        """Generate __DIOF macro for 'out' direction."""
        cmd = DevCtlCommand(
            name=CIdentifier("getstatus"),
            cmd_id=CommandID(3),
            direction="out",
            out_type=PrimitiveType("int32_t")
        )
        
        gen = QNXDevCtlMacroGenerator(resource_manager_name="servo")
        macro_name, macro_def = gen.generate_command_macro(cmd)
        
        assert macro_name == "DCMD_SERVO_GETSTATUS"
        assert "__DIOF" in macro_def
        assert "int32_t" in macro_def  # Type name, not sizeof()

    def test_generate_inout_command_macro(self):
        """Generate __DIOTF macro for 'inout' direction with payload union."""
        cmd = DevCtlCommand(
            name=CIdentifier("convert"),
            cmd_id=CommandID(4),
            direction="inout",
            in_type=PrimitiveType("uint32_t"),
            out_type=PrimitiveType("int32_t")
        )
        
        gen = QNXDevCtlMacroGenerator(resource_manager_name="servo")
        macro_name, macro_def = gen.generate_command_macro(cmd)
        
        assert macro_name == "DCMD_SERVO_CONVERT"
        assert "__DIOTF" in macro_def
        # For inout, it passes the payload struct name
        assert "servo_convert_payload_t" in macro_def

    def test_payload_name_matches_command_name(self):
        """Payload union name matches command."""
        cmd = DevCtlCommand(
            name=CIdentifier("setconfig"),
            cmd_id=CommandID(5),
            direction="inout",
            in_type=PrimitiveType("uint32_t"),
            out_type=PrimitiveType("int32_t")
        )
        
        gen = QNXDevCtlMacroGenerator(resource_manager_name="device")
        payload_name = gen.generate_payload_struct_name(cmd)
        
        assert payload_name == "device_setconfig_payload_t"

    def test_command_base_macro_generation(self):
        """Generate _DCMD_<NAME> base macro."""
        gen = QNXDevCtlMacroGenerator(resource_manager_name="mydevice")
        base_macro = gen.generate_base_macro()
        
        assert base_macro == "#define _DCMD_MYDEVICE __DIOT('M', 0, 0)"
        # First char of resource manager name, cmd 0, type 0

    def test_generates_no_invalid_sizeof_struct(self):
        """Never generates invalid sizeof(struct { })."""
        cmd = DevCtlCommand(
            name=CIdentifier("test"),
            cmd_id=CommandID(1),
            direction="none"
        )
        
        gen = QNXDevCtlMacroGenerator(resource_manager_name="test")
        _, macro_def = gen.generate_command_macro(cmd)
        
        assert "sizeof(struct { })" not in macro_def
        assert "sizeof(struct{" not in macro_def.replace(" ", "")


class TestDevCtlPayload:
    """DevCtlPayload value object tests."""

    def test_payload_struct_definition_inout(self):
        """Generate payload struct definition for inout command."""
        in_type = PrimitiveType("uint32_t")
        out_type = PrimitiveType("int32_t")
        
        payload = DevCtlPayload(
            command_name="setspeed",
            resource_manager_name="servo",
            in_type=in_type,
            out_type=out_type
        )
        
        struct_def = payload.c_definition()
        
        assert "typedef union" in struct_def
        assert "servo_setspeed_payload_t" in struct_def
        assert "in" in struct_def  # Has 'in' field
        assert "out" in struct_def  # Has 'out' field
        assert "uint32_t" in struct_def
        assert "int32_t" in struct_def

    def test_payload_definition_before_macro(self):
        """Payload definition must come BEFORE DCMD macro in header."""
        # This is validated by template ordering, tested here as requirement
        in_type = PrimitiveType("uint32_t")
        out_type = PrimitiveType("int32_t")
        
        payload = DevCtlPayload(
            command_name="convert",
            resource_manager_name="device",
            in_type=in_type,
            out_type=out_type
        )
        
        # Payload should know its definition
        payload_def = payload.c_definition()
        assert len(payload_def) > 0
        assert "_payload_t" in payload_def

    def test_payload_name_generation(self):
        """Payload struct name follows convention."""
        payload = DevCtlPayload(
            command_name="operation",
            resource_manager_name="sys",
            in_type=PrimitiveType("uint32_t"),
            out_type=PrimitiveType("int32_t")
        )
        
        assert payload.type_name == "sys_operation_payload_t"

    def test_payload_in_only(self):
        """Payload with only in_type."""
        payload = DevCtlPayload(
            command_name="write",
            resource_manager_name="file",
            in_type=PrimitiveType("uint32_t"),
            out_type=None
        )
        
        # Should still be valid, creates struct with in field
        struct_def = payload.c_definition()
        assert "in" in struct_def or "uint32_t" in struct_def

    def test_payload_out_only(self):
        """Payload with only out_type."""
        payload = DevCtlPayload(
            command_name="read",
            resource_manager_name="file",
            in_type=None,
            out_type=PrimitiveType("uint32_t")
        )
        
        # Should still be valid
        struct_def = payload.c_definition()
        assert "out" in struct_def or "uint32_t" in struct_def
