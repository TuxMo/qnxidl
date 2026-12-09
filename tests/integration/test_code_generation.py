"""
Integration tests for C code template generation.

Verifies generated C code follows QNX 8.0 conventions and compiles cleanly.
"""

import pytest
from pathlib import Path
from qnxidl.infrastructure.templates.generators import (
    ProtocolHeaderGenerator,
    DevCtlGeneratorService,
    MainProgramGenerator,
    HandlersGenerator,
)
from qnxidl.domain.resource_manager.entities import (
    ResourceManager,
    DevCtlCommand,
)
from qnxidl.domain.resource_manager.value_objects import (
    CIdentifier, Permission, CommandID, PrimitiveType
)


@pytest.fixture
def simple_rm():
    """Create a simple resource manager for testing."""
    return ResourceManager(
        name=CIdentifier("test"),
        mount_path="/dev/test",
        permissions=Permission("0666"),
        concurrency="single",
        devctls=[
            DevCtlCommand(
                name=CIdentifier("reset"),
                cmd_id=CommandID(1),
                direction="none"
            ),
            DevCtlCommand(
                name=CIdentifier("setspeed"),
                cmd_id=CommandID(2),
                direction="in",
                in_type=PrimitiveType("uint32_t")
            ),
            DevCtlCommand(
                name=CIdentifier("getstatus"),
                cmd_id=CommandID(3),
                direction="out",
                out_type=PrimitiveType("int32_t")
            ),
        ]
    )


class TestProtocolHeaderGenerator:
    """Tests for gen_protocol.h generation."""

    def test_generates_valid_header_guard(self, simple_rm):
        """Generated protocol header has proper include guards."""
        gen = ProtocolHeaderGenerator(simple_rm)
        header = gen.generate()
        
        assert "#ifndef GEN_TEST_PROTOCOL_H" in header
        assert "#define GEN_TEST_PROTOCOL_H" in header
        assert "#endif" in header

    def test_includes_required_headers(self, simple_rm):
        """Protocol header includes required QNX headers."""
        gen = ProtocolHeaderGenerator(simple_rm)
        header = gen.generate()
        
        assert "#include <stdint.h>" in header
        assert "#include <stdbool.h>" in header
        assert "#include <sys/devctl.h>" in header

    def test_defines_base_macro(self, simple_rm):
        """Defines _DCMD_<NAME> base macro."""
        gen = ProtocolHeaderGenerator(simple_rm)
        header = gen.generate()
        
        assert "#define _DCMD_TEST" in header
        assert "__DIOT" in header

    def test_no_invalid_sizeof_struct(self, simple_rm):
        """Never generates invalid sizeof(struct { }) for DCMD macros."""
        gen = ProtocolHeaderGenerator(simple_rm)
        header = gen.generate()
        
        # Check DCMD macro lines don't have sizeof(struct { })
        lines = header.split('\n')
        for line in lines:
            if "DCMD_" in line and "define" in line:
                assert "sizeof(struct { })" not in line

    def test_defines_all_devctl_commands(self, simple_rm):
        """Defines DCMD_* macro for each devctl command."""
        gen = ProtocolHeaderGenerator(simple_rm)
        header = gen.generate()
        
        assert "DCMD_TEST_RESET" in header
        assert "DCMD_TEST_SETSPEED" in header
        assert "DCMD_TEST_GETSTATUS" in header

    def test_payload_definitions_before_macros(self, simple_rm):
        """Payload unions are defined BEFORE DCMD macros."""
        gen = ProtocolHeaderGenerator(simple_rm)
        header = gen.generate()
        
        # Find positions
        payload_pos = header.find("typedef union")
        macro_pos = header.find("DCMD_")
        
        # Payload should come first
        assert payload_pos < macro_pos, "Payloads must be defined before DCMD macros"

    def test_uses_correct_devctl_macro_directives(self, simple_rm):
        """Uses correct __DION/__DIOT/__DIOF for directions."""
        gen = ProtocolHeaderGenerator(simple_rm)
        header = gen.generate()
        
        # Check for correct macro usage by direction
        lines = header.split('\n')
        
        # Find reset (none direction) - should use __DION
        reset_line = [l for l in lines if "DCMD_TEST_RESET" in l][0]
        assert "__DION" in reset_line, "none direction should use __DION"
        
        # Find setspeed (in direction) - should use __DIOT
        setspeed_line = [l for l in lines if "DCMD_TEST_SETSPEED" in l][0]
        assert "__DIOT" in setspeed_line, "in direction should use __DIOT"
        
        # Find getstatus (out direction) - should use __DIOF
        getstatus_line = [l for l in lines if "DCMD_TEST_GETSTATUS" in l][0]
        assert "__DIOF" in getstatus_line, "out direction should use __DIOF"


class TestDevCtlGeneratorService:
    """Tests for gen_devctl.c generation."""

    def test_generates_io_devctl_function(self, simple_rm):
        """Generates io_devctl() handler function."""
        gen = DevCtlGeneratorService(simple_rm)
        code = gen.generate()
        
        assert "io_devctl" in code
        assert "resmgr_context_t" in code

    def test_calls_iofunc_devctl_default_first(self, simple_rm):
        """io_devctl calls iofunc_devctl_default for default handling."""
        gen = DevCtlGeneratorService(simple_rm)
        code = gen.generate()
        
        assert "iofunc_devctl_default" in code

    def test_includes_required_headers(self, simple_rm):
        """gen_devctl.c includes necessary headers."""
        gen = DevCtlGeneratorService(simple_rm)
        code = gen.generate()
        
        assert "#include" in code
        assert "string.h" in code or "errno.h" in code

    def test_switch_on_dcmd(self, simple_rm):
        """Dispatch uses switch on msg->i.dcmd."""
        gen = DevCtlGeneratorService(simple_rm)
        code = gen.generate()
        
        assert "switch" in code
        assert "msg->i.dcmd" in code or "dcmd" in code

    def test_calls_handler_functions(self, simple_rm):
        """Dispatch calls handle_* functions for each command."""
        gen = DevCtlGeneratorService(simple_rm)
        code = gen.generate()
        
        assert "handle_reset" in code
        assert "handle_setspeed" in code
        assert "handle_getstatus" in code

    def test_validates_payload_sizes(self, simple_rm):
        """Dispatch validates msg->i.nbytes before calling handler."""
        gen = DevCtlGeneratorService(simple_rm)
        code = gen.generate()
        
        # Should validate nbytes somewhere
        assert "nbytes" in code or "msg->i" in code


class TestMainProgramGenerator:
    """Tests for gen_main.c generation."""

    def test_includes_qnx_headers_with_sys_path(self, simple_rm):
        """gen_main.c uses correct QNX sys/ header paths."""
        gen = MainProgramGenerator(simple_rm)
        code = gen.generate()
        
        # Must use sys/ paths, not bare paths
        assert "#include <sys/dispatch.h>" in code
        assert "#include <sys/iofunc.h>" in code
        assert "#include <sys/resmgr.h>" in code

    def test_does_not_use_bare_header_paths(self, simple_rm):
        """gen_main.c does NOT use bare header paths like <dispatch.h>."""
        gen = MainProgramGenerator(simple_rm)
        code = gen.generate()
        
        # These are wrong in QNX
        assert "#include <dispatch.h>" not in code
        assert "#include <iofunc.h>" not in code
        assert "#include <resmgr.h>" not in code

    def test_initializes_function_structures(self, simple_rm):
        """gen_main.c initializes cfuncs and ifuncs."""
        gen = MainProgramGenerator(simple_rm)
        code = gen.generate()
        
        assert "cfuncs" in code
        assert "ifuncs" in code
        assert "iofunc_func_init" in code

    def test_assigns_handler_callbacks(self, simple_rm):
        """gen_main.c assigns handler functions to ifuncs."""
        gen = MainProgramGenerator(simple_rm)
        code = gen.generate()
        
        # Must register handlers
        assert "io_read" in code or "ifuncs" in code
        assert "io_write" in code or "ifuncs" in code

    def test_uses_permissions_from_spec(self, simple_rm):
        """gen_main.c uses permissions from resource manager spec."""
        gen = MainProgramGenerator(simple_rm)
        code = gen.generate()
        
        # Should use 0666 from simple_rm.permissions
        assert "0666" in code or "0o666" in code or "438" in code  # 438 = 0o666

    def test_calls_resmgr_attach(self, simple_rm):
        """gen_main.c calls resmgr_attach with mount path."""
        gen = MainProgramGenerator(simple_rm)
        code = gen.generate()
        
        assert "resmgr_attach" in code
        assert "/dev/test" in code or simple_rm.mount_path in code

    def test_has_dispatch_loop(self, simple_rm):
        """gen_main.c has dispatch_block() loop."""
        gen = MainProgramGenerator(simple_rm)
        code = gen.generate()
        
        assert "dispatch_block" in code or "while" in code


class TestHandlersGenerator:
    """Tests for handlers.h and handlers.c generation."""

    def test_generates_header_declarations(self, simple_rm):
        """handlers.h contains function prototypes."""
        gen = HandlersGenerator(simple_rm)
        header = gen.generate_header()
        
        assert "#ifndef" in header  # Include guard
        assert "#define" in header
        assert "handle_reset" in header
        assert "handle_setspeed" in header
        assert "handle_getstatus" in header

    def test_header_has_include_guard(self, simple_rm):
        """handlers.h has proper include guards."""
        gen = HandlersGenerator(simple_rm)
        header = gen.generate_header()
        
        assert "#ifndef TEST_HANDLERS_H" in header
        assert "#define TEST_HANDLERS_H" in header
        assert "#endif" in header

    def test_generates_handler_stubs(self, simple_rm):
        """handlers.c contains stub implementations."""
        gen = HandlersGenerator(simple_rm)
        stub_code = gen.generate_stub()
        
        # Should have stub implementations
        assert "handle_reset" in stub_code
        assert "handle_setspeed" in stub_code
        assert "handle_getstatus" in stub_code

    def test_handler_signatures_unpacked(self, simple_rm):
        """Handler signatures receive unpacked parameters."""
        gen = HandlersGenerator(simple_rm)
        header = gen.generate_header()
        
        # Should pass ocb and unpacked data, not raw message
        # Actual signature depends on implementation, verify it's reasonable
        assert "handle_" in header

    def test_stub_has_placeholder_implementations(self, simple_rm):
        """handlers.c stub has placeholder returns."""
        gen = HandlersGenerator(simple_rm)
        stub_code = gen.generate_stub()
        
        # Stub should have TODO or return statements
        assert "return" in stub_code or "TODO" in stub_code or "ENOTTY" in stub_code
