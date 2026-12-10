"""
Tests for core server generation ().
Tests all C template rendering for QNX server implementation.
"""

import pytest

from qnxidl.codegen import CodeGenerator
from qnxidl.ir import build_ir
from qnxidl.schema import DevCtlCommand, ResmgrSpec


class TestServerCodeGeneration:
    """Tests for core server code generation."""

    def setup_method(self):
        self.gen = CodeGenerator()

    def test_gen_resmgr_header_minimal(self):
        """gen_resmgr.h for minimal spec."""
        spec = ResmgrSpec(name="test", mount_path="/dev/test")
        ir = build_ir(spec)
        code = self.gen.render_resmgr_header(ir)

        assert "#define GEN_TEST_RESMGR_H" in code
        assert "typedef struct" in code
        assert "test_ocb_t" in code
        assert "test_attr_t" in code
        assert "IOFUNC_ATTR_T" in code
        assert "IOFUNC_OCB_T" in code

    def test_gen_resmgr_header_macro_ordering(self):
        """Proper macro ordering for custom attr/ocb."""
        spec = ResmgrSpec(name="device", mount_path="/dev/device")
        ir = build_ir(spec)
        code = self.gen.render_resmgr_header(ir)

        lines = code.split("\n")
        iofunc_attr_line = None
        iofunc_ocb_line = None
        dispatch_include_line = None

        for i, line in enumerate(lines):
            if "IOFUNC_ATTR_T" in line and "#define" in line:
                iofunc_attr_line = i
            if "IOFUNC_OCB_T" in line and "#define" in line:
                iofunc_ocb_line = i
            if "#include <sys/dispatch.h>" in line:
                dispatch_include_line = i

        assert iofunc_attr_line is not None
        assert iofunc_ocb_line is not None
        assert dispatch_include_line is not None
        assert iofunc_attr_line < dispatch_include_line
        assert iofunc_ocb_line < dispatch_include_line

    def test_gen_main_dispatcher_setup(self):
        """gen_main.c initializes dispatcher correctly."""
        spec = ResmgrSpec(name="service", mount_path="/dev/service")
        ir = build_ir(spec)
        code = self.gen.render_main_server(ir)

        assert "#include <dispatch.h>" in code
        assert "#include <iofunc.h>" in code
        assert "#include <resmgr.h>" in code
        assert "dispatch_create()" in code
        assert "resmgr_attach(" in code
        assert "/dev/service" in code

    def test_gen_main_signal_handling(self):
        """gen_main.c includes signal handlers."""
        spec = ResmgrSpec(name="srv", mount_path="/dev/srv")
        ir = build_ir(spec)
        code = self.gen.render_main_server(ir)

        assert "SIGINT" in code
        assert "SIGTERM" in code
        assert "signal_handler" in code
        assert "EXIT_FAILURE" in code
        assert "EXIT_SUCCESS" in code

    def test_gen_io_handler_all_operations(self):
        """gen_io.c includes all I/O operations."""
        spec = ResmgrSpec(name="io", mount_path="/dev/io")
        ir = build_ir(spec)
        code = self.gen.render_io_handler(ir)

        assert "io_open(" in code
        assert "io_read(" in code
        assert "io_write(" in code
        assert "io_close_ocb(" in code
        assert "io_ocb_calloc(" in code
        assert "io_ocb_free(" in code

    def test_gen_devctl_dispatcher_switch(self):
        """gen_devctl.c creates command dispatcher switch."""
        spec = ResmgrSpec(
            name="cmd",
            mount_path="/dev/cmd",
            types={"Req": {"fields": [{"name": "x", "type": "int32_t"}]}},
            devctls=[
                DevCtlCommand(name="reset", direction="none"),
                DevCtlCommand(name="execute", direction="in", in_type="Req"),
            ],
        )
        ir = build_ir(spec)
        code = self.gen.render_devctl_dispatcher(ir)

        assert "switch (msg->i.dcmd)" in code
        assert "DCMD_CMD_RESET" in code
        assert "DCMD_CMD_EXECUTE" in code
        assert "handle_reset" in code
        assert "handle_execute" in code

    def test_handlers_stub_generation(self):
        """handlers.c generates handler stubs without comments."""
        spec = ResmgrSpec(
            name="api",
            mount_path="/dev/api",
            types={"Cmd": {"fields": [{"name": "val", "type": "uint32_t"}]}},
            devctls=[
                DevCtlCommand(name="start", direction="in", in_type="Cmd"),
                DevCtlCommand(name="stop", direction="none"),
            ],
        )
        ir = build_ir(spec)
        code = self.gen.render_handlers_stub(ir)

        assert "handle_start" in code
        assert "handle_stop" in code
        assert "ENOSYS" in code
        assert "DEVELOPER EDITED" in code

    def test_client_sdk_implementation_open_close(self):
        """client_sdk.c implements open/close."""
        spec = ResmgrSpec(name="client", mount_path="/dev/client")
        ir = build_ir(spec)
        code = self.gen.render_client_sdk_impl(ir)

        assert "client_open(" in code
        assert "client_close(" in code
        assert "open(path, oflag)" in code
        assert "close(fd)" in code

    def test_client_sdk_implementation_devctls_none(self):
        """client_sdk.c implements none-direction devctl."""
        spec = ResmgrSpec(
            name="simple",
            mount_path="/dev/simple",
            devctls=[DevCtlCommand(name="ping", direction="none")],
        )
        ir = build_ir(spec)
        code = self.gen.render_client_sdk_impl(ir)

        assert "simple_ping(" in code
        assert "devctl(fd, DCMD_SIMPLE_PING" in code

    def test_client_sdk_implementation_devctls_in(self):
        """client_sdk.c implements in-direction devctl."""
        spec = ResmgrSpec(
            name="api",
            mount_path="/dev/api",
            types={"Request": {"fields": [{"name": "id", "type": "uint32_t"}]}},
            devctls=[DevCtlCommand(name="send", direction="in", in_type="Request")],
        )
        ir = build_ir(spec)
        code = self.gen.render_client_sdk_impl(ir)

        assert "api_send(" in code
        assert "const Request *req" in code
        assert "devctl(fd, DCMD_API_SEND" in code

    def test_client_sdk_implementation_devctls_out(self):
        """client_sdk.c implements out-direction devctl."""
        spec = ResmgrSpec(
            name="fetch",
            mount_path="/dev/fetch",
            types={"Response": {"fields": [{"name": "status", "type": "int32_t"}]}},
            devctls=[DevCtlCommand(name="get", direction="out", out_type="Response")],
        )
        ir = build_ir(spec)
        code = self.gen.render_client_sdk_impl(ir)

        assert "fetch_get(" in code
        assert "Response *resp" in code
        assert "devctl(fd, DCMD_FETCH_GET" in code

    def test_client_sdk_implementation_devctls_inout(self):
        """client_sdk.c implements inout-direction devctl."""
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
        code = self.gen.render_client_sdk_impl(ir)

        assert "bidir_exchange(" in code
        assert "const In *req" in code
        assert "Out *resp" in code
        assert "payload.in" in code
        assert "payload.out" in code

    def test_vservo_full_server_generation(self):
        """Full server generation for vservo example."""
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
                "MoveCommand": {"fields": [{"name": "angle_mdeg", "type": "int32_t"}]},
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
                    name="move_servo",
                    direction="inout",
                    in_type="MoveCommand",
                    out_type="MoveAck",
                ),
            ],
        )
        ir = build_ir(spec)

        resmgr_h = self.gen.render_resmgr_header(ir)
        main_c = self.gen.render_main_server(ir)
        devctl_c = self.gen.render_devctl_dispatcher(ir)
        io_c = self.gen.render_io_handler(ir)
        handlers_c = self.gen.render_handlers_stub(ir)
        client_h = self.gen.render_client_sdk(ir)
        client_c = self.gen.render_client_sdk_impl(ir)

        assert "vservo_ocb_t" in resmgr_h
        assert "/dev/vservo" in main_c
        assert "handle_reset" in devctl_c
        assert "handle_set_config" in devctl_c
        assert "handle_move_servo" in devctl_c
        assert "io_open" in io_c
        assert "handle_reset" in handlers_c
        assert "vservo_move_servo" in client_h
        assert "vservo_move_servo" in client_c

    def test_code_generation_includes_proper_headers(self):
        """Generated C code includes proper headers."""
        spec = ResmgrSpec(name="srv", mount_path="/dev/srv")
        ir = build_ir(spec)

        main_c = self.gen.render_main_server(ir)
        io_c = self.gen.render_io_handler(ir)
        devctl_c = self.gen.render_devctl_dispatcher(ir)

        assert "#include" in main_c
        assert "#include" in io_c
        assert "#include" in devctl_c

    def test_code_generation_marked_do_not_edit(self):
        """Auto-generated files marked with DO NOT EDIT."""
        spec = ResmgrSpec(name="device", mount_path="/dev/device")
        ir = build_ir(spec)

        files_to_check = [
            self.gen.render_resmgr_header(ir),
            self.gen.render_main_server(ir),
            self.gen.render_io_handler(ir),
            self.gen.render_devctl_dispatcher(ir),
            self.gen.render_client_sdk(ir),
            self.gen.render_client_sdk_impl(ir),
        ]

        for code in files_to_check:
            assert "DO NOT EDIT" in code or "GENERATED BY qnxidl" in code


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
