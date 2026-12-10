"""
Integration tests for .
Test end-to-end workflow from YAML to generated code.
"""

import tempfile
from pathlib import Path

import pytest

from qnxidl.codegen import CodeGenerator
from qnxidl.file_generator import FileGenerator
from qnxidl.ir import build_ir
from qnxidl.schema import DevCtlCommand, PulseConfig, ResmgrSpec


class TestEndToEndGeneration:
    """Integration tests for complete generation pipeline."""

    def test_vservo_complete_generation(self):
        """Full vservo generation end-to-end."""
        spec = ResmgrSpec(
            name="vservo",
            mount_path="/dev/vservo",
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
        assert len(ir.devctls) == 4
        assert len(ir.pulse_names) == 1

        with tempfile.TemporaryDirectory() as tmpdir:
            gen = FileGenerator(Path(tmpdir), ir)
            files = gen.generate_all()

            assert len(files) == 8
            assert all(path.exists() for path in files.values())

    def test_kvstore_minimal_generation(self):
        """Minimal kvstore generation."""
        spec = ResmgrSpec(
            name="kvstore",
            mount_path="/dev/kvstore",
            types={
                "GetRequest": {"fields": [{"name": "key_len", "type": "uint16_t"}]},
                "GetResponse": {"fields": [{"name": "value_len", "type": "uint16_t"}]},
            },
            devctls=[
                DevCtlCommand(
                    name="set_key",
                    direction="inout",
                    in_type="GetRequest",
                    out_type="GetResponse",
                ),
            ],
        )

        ir = build_ir(spec)
        gen = FileGenerator(Path(tempfile.mkdtemp()), ir)
        files = gen.generate_all()

        assert len(files) >= 5
        assert any("kvstore_client.c" in str(p) for p in files.values())


class TestCodeQuality:
    """Tests for generated code quality."""

    def test_generated_code_includes_guards(self):
        """Header files include guards."""
        spec = ResmgrSpec(name="test", mount_path="/dev/test")
        ir = build_ir(spec)
        gen = CodeGenerator()

        protocol_h = gen.render_protocol_header(ir)
        client_h = gen.render_client_sdk(ir)

        assert "#ifndef GEN_TEST_PROTOCOL_H" in protocol_h
        assert "#endif" in protocol_h
        assert "#ifndef TEST_CLIENT_H" in client_h
        assert "#endif" in client_h

    def test_generated_code_proper_line_length(self):
        """Generated code respects reasonable line lengths."""
        spec = ResmgrSpec(name="test", mount_path="/dev/test")
        ir = build_ir(spec)
        gen = CodeGenerator()

        for renderer in [
            gen.render_protocol_header,
            gen.render_resmgr_header,
            gen.render_main_server,
            gen.render_io_handler,
        ]:
            code = renderer(ir)
            lines = code.split("\n")
            long_lines = [l for l in lines if len(l) > 120]
            assert len(long_lines) < len(lines) // 4, (
                f"Too many long lines in {renderer}"
            )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
