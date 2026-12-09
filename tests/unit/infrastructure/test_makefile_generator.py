"""Tests for Makefile generation."""

import pytest
from qnxidl.infrastructure.templates.makefile_generator import MakefileGenerator
from qnxidl.domain.resource_manager.entities import ResourceManager, DevCtlCommand
from qnxidl.domain.resource_manager.value_objects import (
    CIdentifier, Permission, CommandID, PrimitiveType
)


@pytest.fixture
def rm():
    """Test resource manager."""
    return ResourceManager(
        name=CIdentifier("servo"),
        mount_path="/dev/servo",
        permissions=Permission("0666"),
        concurrency="single",
        devctls=[
            DevCtlCommand(
                name=CIdentifier("get_angle"),
                cmd_id=CommandID(1),
                direction="out",
                out_type=PrimitiveType("uint32_t")
            )
        ]
    )


class TestMakefileGenerator:
    """Tests for Makefile generation."""

    def test_generates_makefile(self, rm):
        """Generates valid Makefile content."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate()
        
        assert makefile
        assert "NAME = servo" in makefile

    def test_includes_server_target(self, rm):
        """Makefile includes $(NAME)_server target."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate()
        
        assert "$(NAME)_server:" in makefile

    def test_includes_client_library_target(self, rm):
        """Makefile includes lib$(NAME)_client.a target."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate()
        
        assert "lib$(NAME)_client.a:" in makefile

    def test_includes_verify_target(self, rm):
        """Makefile includes $(NAME)_verify target."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate()
        
        assert "$(NAME)_verify:" in makefile

    def test_includes_all_generated_sources(self, rm):
        """Makefile references all generated C files."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate()
        
        assert "gen_main.c" in makefile
        assert "gen_io.c" in makefile
        assert "gen_devctl.c" in makefile
        assert "handlers.c" in makefile

    def test_includes_client_sdk_source(self, rm):
        """Makefile references client SDK."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate()
        
        assert "servo_client.c" in makefile

    def test_includes_compiler_flags(self, rm):
        """Makefile includes strict C99 compiler flags."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate()
        
        assert "-std=c99" in makefile
        assert "-Wall" in makefile
        assert "-Wextra" in makefile
        assert "-Werror" in makefile

    def test_host_mode_uses_cc(self, rm):
        """Host mode uses 'cc' compiler."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate(mock_mode=True)
        
        assert "CC ?= cc" in makefile

    def test_host_mode_includes_mock_qnx_path(self, rm):
        """Host mode includes mock_qnx directory."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate(mock_mode=True)
        
        assert "MOCK_QNX_DIR" in makefile
        assert "mock_qnx" in makefile.lower()

    def test_qnx_mode_uses_qcc(self, rm):
        """QNX mode uses 'qcc' compiler."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate(mock_mode=False)
        
        assert "CC ?= qcc" in makefile

    def test_includes_clean_target(self, rm):
        """Makefile includes clean target."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate()
        
        assert "clean:" in makefile
        assert "$(NAME)_server" in makefile

    def test_phony_declarations(self, rm):
        """Makefile declares .PHONY targets."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate()
        
        assert ".PHONY:" in makefile
        assert "all" in makefile
        assert "clean" in makefile

    def test_no_coauthored_trailer(self, rm):
        """Makefile has no co-authored trailer."""
        gen = MakefileGenerator(rm)
        makefile = gen.generate()
        
        assert "Co-authored-by" not in makefile
