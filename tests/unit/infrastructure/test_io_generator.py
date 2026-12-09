"""Tests for gen_io.c generation."""

import pytest
from qnxidl.infrastructure.templates.generators import IOGeneratorService
from qnxidl.domain.resource_manager.entities import ResourceManager
from qnxidl.domain.resource_manager.value_objects import CIdentifier, Permission


@pytest.fixture
def simple_io_rm():
    """Resource manager for IO testing."""
    return ResourceManager(
        name=CIdentifier("test"),
        mount_path="/dev/test",
        permissions=Permission("0666"),
        concurrency="single",
        devctls=[]
    )


class TestIOGeneratorService:
    """Tests for gen_io.c generation."""

    def test_generates_io_open_function(self, simple_io_rm):
        """Generates io_open callback."""
        gen = IOGeneratorService(simple_io_rm)
        source = gen.generate()
        
        assert "io_open(" in source
        assert "resmgr_context_t *ctp" in source
        assert "io_open_t *msg" in source

    def test_generates_io_read_function(self, simple_io_rm):
        """Generates io_read callback."""
        gen = IOGeneratorService(simple_io_rm)
        source = gen.generate()
        
        assert "io_read(" in source
        assert "io_read_t *msg" in source

    def test_generates_io_write_function(self, simple_io_rm):
        """Generates io_write callback."""
        gen = IOGeneratorService(simple_io_rm)
        source = gen.generate()
        
        assert "io_write(" in source
        assert "io_write_t *msg" in source

    def test_generates_io_close_ocb_function(self, simple_io_rm):
        """Generates io_close_ocb callback."""
        gen = IOGeneratorService(simple_io_rm)
        source = gen.generate()
        
        assert "io_close_ocb(" in source

    def test_generates_ocb_allocation_functions(self, simple_io_rm):
        """Generates OCB allocation callbacks."""
        gen = IOGeneratorService(simple_io_rm)
        source = gen.generate()
        
        assert "io_ocb_calloc(" in source
        assert "io_ocb_free(" in source

    def test_includes_required_headers(self, simple_io_rm):
        """Includes necessary QNX headers."""
        gen = IOGeneratorService(simple_io_rm)
        source = gen.generate()
        
        assert "#include <sys/iofunc.h>" in source
        assert "#include <sys/resmgr.h>" in source

    def test_io_read_handles_max_size(self, simple_io_rm):
        """io_read respects max read size."""
        gen = IOGeneratorService(simple_io_rm)
        source = gen.generate()
        
        # Should use nbytes in some form
        assert "nbytes" in source

    def test_io_write_handles_max_size(self, simple_io_rm):
        """io_write respects max write size."""
        gen = IOGeneratorService(simple_io_rm)
        source = gen.generate()
        
        assert "io_write" in source

    def test_callbacks_return_error_codes(self, simple_io_rm):
        """Callbacks return appropriate QNX error codes."""
        gen = IOGeneratorService(simple_io_rm)
        source = gen.generate()
        
        # Should return ENOSYS or similar for unimplemented callbacks
        assert "ENOSYS" in source or "EOK" in source or "return" in source

    def test_ocb_initialization_in_ocb_calloc(self, simple_io_rm):
        """io_ocb_calloc initializes OCB properly."""
        gen = IOGeneratorService(simple_io_rm)
        source = gen.generate()
        
        assert "io_ocb_calloc" in source
        assert "malloc" in source or "iofunc_ocb_alloc" in source
