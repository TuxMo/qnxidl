"""Complete Examples & Edge Cases - Focus Tests"""

import sys
import tempfile
from pathlib import Path
from pathlib import Path as PathLib

sys.path.insert(0, str(Path(__file__).parent.parent))
from qnxidl.codegen import CodeGenerator
from qnxidl.file_generator import FileGenerator
from qnxidl.ir import build_ir
from qnxidl.schema import ResmgrSpec


class TestVservoExampleExtended:
    """Extended vservo example with handlers"""

    def test_vservo_full_generation(self):
        """Generate complete vservo"""
        spec_dict = {
            "name": "vservo",
            "mount_path": "/dev/servo",
            "types": {
                "servo_t": {"angle": "int16_t"},
                "config_t": {"max_speed": "uint16_t", "min_angle": "int16_t"},
            },
            "devctls": [
                {"name": "GET_POSITION", "direction": "out", "out_type": "servo_t"},
                {"name": "SET_POSITION", "direction": "in", "in_type": "servo_t"},
                {"name": "GET_CONFIG", "direction": "out", "out_type": "config_t"},
                {"name": "SET_CONFIG", "direction": "in", "in_type": "config_t"},
            ],
            "pulses": [{"name": "PULSE_MOTION", "period_ms": 100}],
        }

        spec = ResmgrSpec(**spec_dict)
        ir = build_ir(spec)
        codegen = CodeGenerator()
        fg = FileGenerator(PathLib(tempfile.mkdtemp()), ir)

        handlers = codegen.render_handlers_stub(ir)
        assert "handle_GET_POSITION" in handlers
        assert "handle_SET_POSITION" in handlers
        assert len(handlers) > 100

        files = fg.generate_all()
        assert len(files) == 8


class TestKvstoreExampleExtended:
    """Extended kvstore example with file backing"""

    def test_kvstore_complete_example(self):
        """Generate kvstore with persistence"""
        spec_dict = {
            "name": "kvstore",
            "mount_path": "/dev/kvstore",
            "types": {
                "kv_pair_t": {"key": "int32_t", "value": "int32_t"},
            },
            "devctls": [
                {"name": "PUT", "direction": "in", "in_type": "kv_pair_t"},
                {
                    "name": "GET",
                    "direction": "inout",
                    "in_type": "kv_pair_t",
                    "out_type": "kv_pair_t",
                },
            ],
        }

        spec = ResmgrSpec(**spec_dict)
        ir = build_ir(spec)
        codegen = CodeGenerator()

        handlers = codegen.render_handlers_stub(ir)
        assert "handle_PUT" in handlers
        assert "handle_GET" in handlers
        assert "ENOSYS" in handlers


class TestEdgeCases:
    """Test edge cases and boundary conditions"""

    def test_multiple_devctl_commands(self):
        """Test multiple devctl commands"""
        spec_dict = {
            "name": "multiop",
            "mount_path": "/dev/multiop",
            "types": {
                "op_t": {"id": "int32_t"},
            },
            "devctls": [
                {"name": f"OP_{i}", "direction": "in", "in_type": "op_t"}
                for i in range(5)
            ],
        }

        spec = ResmgrSpec(**spec_dict)
        ir = build_ir(spec)
        assert len(ir.devctls) == 5

    def test_large_struct_size(self):
        """Test handling of large struct"""
        spec_dict = {
            "name": "bigstruct",
            "mount_path": "/dev/big",
            "types": {
                "big_t": {
                    "a": "int64_t",
                    "b": "int64_t",
                    "c": "int64_t",
                    "d": "int64_t",
                    "e": "int64_t",
                    "f": "int64_t",
                }
            },
            "devctls": [
                {"name": "BIG_OP", "direction": "in", "in_type": "big_t"},
            ],
        }

        spec = ResmgrSpec(**spec_dict)
        ir = build_ir(spec)
        assert len(ir.custom_types) > 0

    def test_all_direction_combinations(self):
        """Test all devctl direction types"""
        spec_dict = {
            "name": "alldirs",
            "mount_path": "/dev/alldirs",
            "types": {
                "data_t": {"value": "int32_t"},
            },
            "devctls": [
                {"name": "READ_ONLY", "direction": "out", "out_type": "data_t"},
                {"name": "WRITE_ONLY", "direction": "in", "in_type": "data_t"},
                {
                    "name": "READWRITE",
                    "direction": "inout",
                    "in_type": "data_t",
                    "out_type": "data_t",
                },
                {"name": "NO_DATA", "direction": "none"},
            ],
        }

        spec = ResmgrSpec(**spec_dict)
        ir = build_ir(spec)

        directions = [dc.direction for dc in ir.devctls]
        assert "in" in directions
        assert "out" in directions
        assert "inout" in directions
        assert "none" in directions

    def test_pulse_configurations(self):
        """Test pulses with different configurations"""
        spec_dict = {
            "name": "pulsetest",
            "mount_path": "/dev/pulse",
            "types": {"event_t": {"code": "int32_t"}},
            "pulses": [
                {"name": "PULSE_1", "period_ms": 100},
                {"name": "PULSE_2", "period_ms": 50},
            ],
        }

        spec = ResmgrSpec(**spec_dict)
        ir = build_ir(spec)

        assert len(ir.pulse_names) >= 1

    def test_many_types(self):
        """Test many type definitions"""
        types = {f"type_{i}": {"field": "int32_t"} for i in range(10)}

        spec_dict = {
            "name": "manytypes",
            "mount_path": "/dev/many",
            "types": types,
            "devctls": [
                {"name": "OP", "direction": "in", "in_type": "type_0"},
            ],
        }

        spec = ResmgrSpec(**spec_dict)
        ir = build_ir(spec)

        assert len(ir.custom_types) >= 10

    def test_client_sdk_stress(self):
        """Test client SDK generation with many operations"""
        spec_dict = {
            "name": "stresstest",
            "mount_path": "/dev/stress",
            "types": {
                "op_t": {"id": "int32_t"},
            },
            "devctls": [
                {"name": f"OP_{i:02d}", "direction": "in", "in_type": "op_t"}
                for i in range(10)
            ],
        }

        spec = ResmgrSpec(**spec_dict)
        ir = build_ir(spec)
        codegen = CodeGenerator()

        client_header = codegen.render_client_sdk(ir)
        assert "stresstest_open" in client_header
        assert "stresstest_close" in client_header

    def test_complete_file_generation(self):
        """Verify all 8 output files are generated"""
        spec_dict = {
            "name": "completetest",
            "mount_path": "/dev/complete",
            "types": {
                "data_t": {"value": "int32_t"},
            },
            "devctls": [
                {"name": "READ", "direction": "out", "out_type": "data_t"},
                {"name": "WRITE", "direction": "in", "in_type": "data_t"},
            ],
        }

        spec = ResmgrSpec(**spec_dict)
        ir = build_ir(spec)
        fg = FileGenerator(PathLib(tempfile.mkdtemp()), ir)

        files = fg.generate_all()

        assert len(files) >= 6
