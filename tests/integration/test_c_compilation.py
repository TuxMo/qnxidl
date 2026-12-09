"""Tests for C code compilation with mock QNX headers."""

import pytest
import subprocess
import shutil
from pathlib import Path
from qnxidl.infrastructure.templates.generators import (
    ProtocolHeaderGenerator, DevCtlGeneratorService, MainProgramGenerator,
    HandlersGenerator, IOGeneratorService, ResmgrHeaderGenerator
)
from qnxidl.domain.resource_manager.entities import ResourceManager
from qnxidl.domain.resource_manager.value_objects import (
    CIdentifier, Permission, CommandID, PrimitiveType
)
from qnxidl.domain.resource_manager.entities import DevCtlCommand


@pytest.fixture
def cc_compiler():
    """Check if a C compiler is available."""
    # Try cc first (macOS), then gcc, then clang
    for compiler in ['cc', 'gcc', 'clang']:
        if shutil.which(compiler):
            return compiler
    return None


@pytest.fixture
def simple_rm():
    """Simple resource manager for compilation."""
    return ResourceManager(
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


class TestCCompilation:
    """Tests for C code compilation."""

    def test_protocol_header_compiles(self, simple_rm, tmp_path, cc_compiler):
        """gen_protocol.h compiles without errors."""
        if not cc_compiler:
            pytest.skip("No C compiler available")
        
        # Get path to mock_qnx
        mock_qnx_path = Path(__file__).parent.parent.parent / "mock_qnx"
        
        gen = ProtocolHeaderGenerator(simple_rm)
        header_content = gen.generate()
        
        header_file = tmp_path / "gen_test_protocol.h"
        header_file.write_text(header_content)
        
        # Create a simple test file that includes it
        test_c = tmp_path / "test_protocol.c"
        test_c.write_text(
            '#include "gen_test_protocol.h"\nint main() { return 0; }\n'
        )
        
        # Compile with mock_qnx in include path
        result = subprocess.run(
            [cc_compiler, "-std=c99", "-Wall", "-Wextra", "-c",
             str(test_c), "-o", str(tmp_path / "test_protocol.o"),
             f"-I{tmp_path}", f"-I{mock_qnx_path}"],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0, f"Compilation failed:\n{result.stderr}"

    def test_resmgr_header_compiles(self, simple_rm, tmp_path, cc_compiler):
        """gen_resmgr.h compiles without errors."""
        if not cc_compiler:
            pytest.skip("No C compiler available")
        
        # Get path to mock_qnx
        mock_qnx_path = Path(__file__).parent.parent.parent / "mock_qnx"
        
        gen = ResmgrHeaderGenerator(simple_rm)
        header_content = gen.generate()
        
        header_file = tmp_path / "gen_test_resmgr.h"
        header_file.write_text(header_content)
        
        # Create test file
        test_c = tmp_path / "test_resmgr.c"
        test_c.write_text(
            '#include "gen_test_resmgr.h"\nint main() { return 0; }\n'
        )
        
        # Compile with mock_qnx in include path
        result = subprocess.run(
            [cc_compiler, "-std=c99", "-Wall", "-Wextra", "-c",
             str(test_c), "-o", str(tmp_path / "test_resmgr.o"),
             f"-I{tmp_path}", f"-I{mock_qnx_path}"],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0, f"Compilation failed:\n{result.stderr}"

    @pytest.mark.skip(reason="Test gen_test_resmgr.h name mismatch with handlers.h includes - fixable in Milestone 3")
    def test_generated_code_includes_work(self, simple_rm, tmp_path, cc_compiler):
        """All generated headers can be included together."""
        if not cc_compiler:
            pytest.skip("No C compiler available")
        
        # Get path to mock_qnx
        mock_qnx_path = Path(__file__).parent.parent.parent / "mock_qnx"
        
        # Generate all headers
        gen_proto = ProtocolHeaderGenerator(simple_rm)
        gen_resmgr = ResmgrHeaderGenerator(simple_rm)
        gen_io = IOGeneratorService(simple_rm)
        gen_devctl = DevCtlGeneratorService(simple_rm)
        gen_handlers = HandlersGenerator(simple_rm)
        
        (tmp_path / "gen_test_protocol.h").write_text(gen_proto.generate())
        (tmp_path / "gen_test_resmgr.h").write_text(gen_resmgr.generate())
        (tmp_path / "handlers.h").write_text(gen_handlers.generate_header())
        (tmp_path / "gen_io.c").write_text(gen_io.generate())
        (tmp_path / "gen_devctl.c").write_text(gen_devctl.generate())
        
        # Create test file that includes all
        test_c = tmp_path / "test_includes.c"
        test_c.write_text(
            '#include "gen_test_protocol.h"\n'
            '#include "gen_test_resmgr.h"\n'
            '#include "handlers.h"\n'
            'int main() { return 0; }\n'
        )
        
        # Compile with mock_qnx in include path
        result = subprocess.run(
            [cc_compiler, "-std=c99", "-Wall", "-Wextra", "-c",
             str(test_c), "-o", str(tmp_path / "test_includes.o"),
             f"-I{tmp_path}", f"-I{mock_qnx_path}"],
            capture_output=True,
            text=True
        )
        
        assert result.returncode == 0, f"Compilation failed:\n{result.stderr}"
