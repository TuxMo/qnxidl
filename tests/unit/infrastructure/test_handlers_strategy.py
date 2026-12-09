"""Tests for handlers.h/c file generation strategy."""

import pytest
from pathlib import Path
from qnxidl.infrastructure.file_strategy import HandlersFileStrategy
from qnxidl.domain.resource_manager.entities import ResourceManager, DevCtlCommand
from qnxidl.domain.resource_manager.value_objects import (
    CIdentifier, Permission, CommandID, PrimitiveType
)


@pytest.fixture
def simple_rm_with_devctl():
    """RM with one devctl command."""
    rm = ResourceManager(
        name=CIdentifier("test"),
        mount_path="/dev/test",
        permissions=Permission("0666"),
        concurrency="single",
        devctls=[
            DevCtlCommand(
                name=CIdentifier("get_state"),
                cmd_id=CommandID(1),
                direction="out",
                out_type=PrimitiveType("uint32_t")
            )
        ]
    )
    return rm


class TestHandlersFileStrategy:
    """Tests for handlers.h/c file generation strategy."""

    def test_generates_handlers_header_always(self, simple_rm_with_devctl, tmp_path):
        """handlers.h is always regenerated."""
        strategy = HandlersFileStrategy(simple_rm_with_devctl, tmp_path)
        
        h_file, c_file = strategy.generate()
        
        assert h_file is not None
        assert "handlers.h" in str(h_file)
        assert h_file.name == "handlers.h"

    def test_header_contains_prototypes(self, simple_rm_with_devctl, tmp_path):
        """handlers.h contains function prototypes."""
        strategy = HandlersFileStrategy(simple_rm_with_devctl, tmp_path)
        
        h_file, c_file = strategy.generate()
        content = h_file.read_text()
        
        assert "#ifndef" in content
        assert "#define" in content
        assert "handle_get_state" in content
        assert ";" in content  # prototypes have semicolons

    def test_generates_handlers_source_if_missing(self, simple_rm_with_devctl, tmp_path):
        """handlers.c is generated only if it doesn't exist."""
        strategy = HandlersFileStrategy(simple_rm_with_devctl, tmp_path)
        
        h_file, c_file = strategy.generate()
        
        # First time should create it
        assert c_file is not None
        assert c_file.exists()
        content1 = c_file.read_text()

    def test_preserves_existing_handlers_source(self, simple_rm_with_devctl, tmp_path):
        """handlers.c is NOT overwritten if it exists."""
        strategy = HandlersFileStrategy(simple_rm_with_devctl, tmp_path)
        
        # Create handlers.c with user code
        handlers_c = tmp_path / "handlers.c"
        user_code = "// User implementation\nint x = 42;"
        handlers_c.write_text(user_code)
        
        # Generate
        h_file, c_file = strategy.generate()
        
        # Should NOT overwrite
        actual = handlers_c.read_text()
        assert actual == user_code, "User code should not be overwritten"

    def test_header_has_include_guards(self, simple_rm_with_devctl, tmp_path):
        """handlers.h has proper include guards."""
        strategy = HandlersFileStrategy(simple_rm_with_devctl, tmp_path)
        
        h_file, c_file = strategy.generate()
        content = h_file.read_text()
        
        assert "#ifndef" in content
        assert "#endif" in content

    def test_source_includes_header(self, simple_rm_with_devctl, tmp_path):
        """Generated handlers.c includes handlers.h."""
        strategy = HandlersFileStrategy(simple_rm_with_devctl, tmp_path)
        
        h_file, c_file = strategy.generate()
        content = c_file.read_text()
        
        assert '#include "handlers.h"' in content

    def test_source_has_stub_implementations(self, simple_rm_with_devctl, tmp_path):
        """Generated handlers.c has function stubs."""
        strategy = HandlersFileStrategy(simple_rm_with_devctl, tmp_path)
        
        h_file, c_file = strategy.generate()
        content = c_file.read_text()
        
        assert "handle_get_state(" in content
        assert "{" in content
        assert "}" in content

    def test_returns_tuple_with_paths(self, simple_rm_with_devctl, tmp_path):
        """Strategy returns (handlers_h_path, handlers_c_path)."""
        strategy = HandlersFileStrategy(simple_rm_with_devctl, tmp_path)
        
        result = strategy.generate()
        
        assert isinstance(result, tuple)
        assert len(result) == 2
        h_path, c_path = result
        assert h_path.name == "handlers.h"
        assert c_path.name == "handlers.c"
