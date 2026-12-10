"""
Tests for code generation layer ().
Tests Jinja2 template rendering and C code output validation.
"""

import pytest

from qnxidl.codegen import CodeGenerator
from qnxidl.ir import build_ir
from qnxidl.schema import DevCtlCommand, ResmgrSpec


class TestCodeGenerator:
    """Tests for CodeGenerator class."""

    def setup_method(self):
        """Set up code generator for each test."""
        self.gen = CodeGenerator()

    def test_codegen_initialization(self):
        """Code generator initializes with templates."""
        assert self.gen.env is not None
        assert self.gen.env.loader is not None

    def test_render_protocol_header_minimal(self):
        """Render protocol header for minimal spec."""
        spec = ResmgrSpec(name="test", mount_path="/dev/test")
        ir = build_ir(spec)
        code = self.gen.render_protocol_header(ir)

        assert "GEN_TEST_PROTOCOL_H" in code
        assert "#ifndef GEN_TEST_PROTOCOL_H" in code
        assert "#include <stdint.h>" in code
        assert "#include <stdbool.h>" in code
        assert "#include <devctl.h>" in code

    def test_render_protocol_header_includes_types(self):
        """Protocol header includes custom type definitions."""
        spec = ResmgrSpec(
            name="simple",
            mount_path="/dev/simple",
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
        code = self.gen.render_protocol_header(ir)

        assert "typedef struct" in code
        assert "} Config;" in code
        assert "bool enabled;" in code
        assert "uint32_t count;" in code

    def test_render_protocol_header_devctl_macros(self):
        """Protocol header includes devctl command macros."""
        spec = ResmgrSpec(
            name="cmd",
            mount_path="/dev/cmd",
            types={
                "Req": {"fields": [{"name": "x", "type": "int32_t"}]},
                "Resp": {"fields": [{"name": "y", "type": "int32_t"}]},
            },
            devctls=[
                DevCtlCommand(name="reset", direction="none"),
                DevCtlCommand(name="get_status", direction="out", out_type="Resp"),
            ],
        )
        ir = build_ir(spec)
        code = self.gen.render_protocol_header(ir)

        assert "DCMD_CMD_RESET" in code
        assert "DCMD_CMD_GET_STATUS" in code
        assert "__DION" in code or "DION" in code
        assert "__DIOF" in code or "DIOF" in code

    def test_render_protocol_header_inout_union(self):
        """Protocol header includes union for inout commands."""
        spec = ResmgrSpec(
            name="bidir",
            mount_path="/dev/bidir",
            types={
                "In": {"fields": [{"name": "a", "type": "int32_t"}]},
                "Out": {"fields": [{"name": "b", "type": "int32_t"}]},
            },
            devctls=[
                DevCtlCommand(
                    name="exchange",
                    direction="inout",
                    in_type="In",
                    out_type="Out",
                ),
            ],
        )
        ir = build_ir(spec)
        code = self.gen.render_protocol_header(ir)

        assert "typedef union" in code
        assert "bidir_exchange_payload_t" in code
        assert "In in;" in code
        assert "Out out;" in code

    def test_render_client_sdk_header(self):
        """Render client SDK header file."""
        spec = ResmgrSpec(
            name="device",
            mount_path="/dev/device",
            types={
                "Cmd": {"fields": [{"name": "val", "type": "uint32_t"}]},
                "Result": {"fields": [{"name": "code", "type": "int32_t"}]},
            },
            devctls=[
                DevCtlCommand(
                    name="execute", direction="inout", in_type="Cmd", out_type="Result"
                ),
            ],
        )
        ir = build_ir(spec)
        code = self.gen.render_client_sdk(ir)

        assert "DEVICE_CLIENT_H" in code
        assert "device_fd_t" in code
        assert "device_open" in code
        assert "device_close" in code
        assert "device_execute" in code

    def test_render_client_sdk_function_signatures(self):
        """Client SDK includes correct function signatures."""
        spec = ResmgrSpec(
            name="api",
            mount_path="/dev/api",
            types={
                "ReqType": {"fields": [{"name": "x", "type": "int32_t"}]},
                "RespType": {"fields": [{"name": "y", "type": "int32_t"}]},
            },
            devctls=[
                DevCtlCommand(name="none_cmd", direction="none"),
                DevCtlCommand(name="in_cmd", direction="in", in_type="ReqType"),
                DevCtlCommand(name="out_cmd", direction="out", out_type="RespType"),
                DevCtlCommand(
                    name="both_cmd",
                    direction="inout",
                    in_type="ReqType",
                    out_type="RespType",
                ),
            ],
        )
        ir = build_ir(spec)
        code = self.gen.render_client_sdk(ir)

        assert "api_none_cmd(api_fd_t fd)" in code
        assert "api_in_cmd(api_fd_t fd, const ReqType *req)" in code
        assert "api_out_cmd(api_fd_t fd, RespType *resp)" in code
        assert "api_both_cmd(api_fd_t fd, const ReqType *req, RespType *resp)" in code

    def test_codegen_cleans_up_whitespace(self):
        """Generated code has reasonable formatting."""
        spec = ResmgrSpec(name="clean", mount_path="/dev/clean")
        ir = build_ir(spec)
        code = self.gen.render_protocol_header(ir)

        lines = code.split("\n")
        empty_count = sum(1 for line in lines if line.strip() == "")
        assert empty_count < len(lines) // 2, "Too many blank lines"

    def test_generation_produces_valid_c_includes(self):
        """Generated code has valid C preprocessor directives."""
        spec = ResmgrSpec(name="valid", mount_path="/dev/valid")
        ir = build_ir(spec)
        code = self.gen.render_protocol_header(ir)

        assert code.startswith("/* DO NOT EDIT")
        assert "#ifndef" in code
        assert "#define" in code
        assert "#endif" in code
        assert "#include" in code

    def test_vservo_complete_codegen(self):
        """Full code generation for vservo example."""
        spec = ResmgrSpec(
            name="vservo",
            mount_path="/dev/vservo",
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
        )
        ir = build_ir(spec)

        protocol = self.gen.render_protocol_header(ir)
        client = self.gen.render_client_sdk(ir)

        assert "ServoConfig" in protocol
        assert "ServoStatus" in protocol
        assert "MoveCommand" in protocol
        assert "MoveAck" in protocol
        assert "DCMD_VSERVO_RESET" in protocol
        assert "DCMD_VSERVO_SET_CONFIG" in protocol
        assert "DCMD_VSERVO_GET_STATUS" in protocol
        assert "DCMD_VSERVO_MOVE_SERVO" in protocol

        assert "vservo_open" in client
        assert "vservo_close" in client
        assert "vservo_reset" in client
        assert "vservo_set_config" in client
        assert "vservo_get_status" in client
        assert "vservo_move_servo" in client


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
