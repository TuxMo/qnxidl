"""Tests for FileGenerator orchestration."""

import pytest
from pathlib import Path
from qnxidl.infrastructure.file_generator import FileGenerator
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


class TestFileGenerator:
    """Tests for complete file generation orchestration."""

    def test_generates_protocol_header(self, rm, tmp_path):
        """Generates gen_<name>_protocol.h."""
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        assert "protocol_header" in files
        assert files["protocol_header"].exists()
        assert files["protocol_header"].name == "gen_servo_protocol.h"

    def test_generates_resmgr_header(self, rm, tmp_path):
        """Generates gen_<name>_resmgr.h."""
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        assert "resmgr_header" in files
        assert files["resmgr_header"].exists()
        assert files["resmgr_header"].name == "gen_servo_resmgr.h"

    def test_generates_io_source(self, rm, tmp_path):
        """Generates gen_io.c."""
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        assert "io_source" in files
        assert files["io_source"].exists()
        assert files["io_source"].name == "gen_io.c"

    def test_generates_devctl_source(self, rm, tmp_path):
        """Generates gen_devctl.c."""
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        assert "devctl_source" in files
        assert files["devctl_source"].exists()
        assert files["devctl_source"].name == "gen_devctl.c"

    def test_generates_main_source(self, rm, tmp_path):
        """Generates gen_main.c."""
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        assert "main_source" in files
        assert files["main_source"].exists()
        assert files["main_source"].name == "gen_main.c"

    def test_generates_handlers_files(self, rm, tmp_path):
        """Generates handlers.h and handlers.c."""
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        assert "handlers_header" in files
        assert "handlers_source" in files
        assert files["handlers_header"].exists()
        assert files["handlers_source"].exists()

    def test_generates_client_sdk_files(self, rm, tmp_path):
        """Generates <name>_client.h and <name>_client.c."""
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        assert "client_header" in files
        assert "client_source" in files
        assert files["client_header"].exists()
        assert files["client_source"].exists()
        assert files["client_header"].name == "servo_client.h"
        assert files["client_source"].name == "servo_client.c"

    def test_returns_file_dictionary(self, rm, tmp_path):
        """Returns dictionary mapping file types to paths."""
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        assert isinstance(files, dict)
        assert len(files) >= 8  # At least 8 file types

    def test_all_files_in_output_directory(self, rm, tmp_path):
        """All generated files are in output directory."""
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        for file_path in files.values():
            assert file_path.parent == tmp_path

    def test_handlers_c_preserved_on_regeneration(self, rm, tmp_path):
        """handlers.c is not overwritten on second generation."""
        gen = FileGenerator(rm, tmp_path)
        
        # First generation
        files1 = gen.generate_all()
        handlers_c_content1 = files1["handlers_source"].read_text()
        
        # Modify handlers.c
        user_code = "// User implementation\nint x = 42;"
        files1["handlers_source"].write_text(user_code)
        
        # Second generation
        gen2 = FileGenerator(rm, tmp_path)
        files2 = gen2.generate_all()
        handlers_c_content2 = files2["handlers_source"].read_text()
        
        # Should be preserved
        assert handlers_c_content2 == user_code

    def test_handlers_h_updated_on_regeneration(self, rm, tmp_path):
        """handlers.h is updated on second generation."""
        gen = FileGenerator(rm, tmp_path)
        
        # First generation
        files1 = gen.generate_all()
        handlers_h_content1 = files1["handlers_header"].read_text()
        
        # Corrupt handlers.h
        files1["handlers_header"].write_text("// corrupted")
        
        # Second generation
        gen2 = FileGenerator(rm, tmp_path)
        files2 = gen2.generate_all()
        handlers_h_content2 = files2["handlers_header"].read_text()
        
        # Should be regenerated
        assert handlers_h_content2 == handlers_h_content1
