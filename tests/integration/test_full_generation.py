"""Integration tests for C99 compilation against both vservo and kvstore specs."""

import pytest
import subprocess
from pathlib import Path
from qnxidl.application.services import SpecificationService
from qnxidl.infrastructure.file_generator import FileGenerator


@pytest.fixture
def spec_service():
    """YAML specification service."""
    return SpecificationService()


@pytest.fixture
def repo_root():
    """Repository root directory."""
    return Path(__file__).parent.parent.parent


@pytest.fixture
def has_c_compiler():
    """Check if C compiler is available."""
    try:
        subprocess.run(["cc", "--version"], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


class TestVServoCompilation:
    """C99 compilation tests for vservo specification."""

    def test_vservo_spec_loads(self, spec_service, repo_root):
        """Load vservo specification."""
        vservo_spec_path = repo_root / "examples" / "vservo" / "resmgr.yaml"
        assert vservo_spec_path.exists(), f"vservo spec not found at {vservo_spec_path}"
        
        rm = spec_service.load_specification(vservo_spec_path)
        assert rm.name.value == "vservo"

    def test_vservo_generates_all_files(self, spec_service, repo_root, tmp_path):
        """Generate all files for vservo."""
        vservo_spec_path = repo_root / "examples" / "vservo" / "resmgr.yaml"
        rm = spec_service.load_specification(vservo_spec_path)
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        assert len(files) >= 8
        for file_path in files.values():
            assert file_path.exists()

    @pytest.mark.skipif(True, reason="Requires C compiler; skipped in CI")
    def test_vservo_compiles_with_warnings_as_errors(self, spec_service, repo_root, tmp_path, has_c_compiler):
        """VServo generated code compiles with -std=c99 -Wall -Wextra -Werror."""
        if not has_c_compiler:
            pytest.skip("No C compiler available")

        vservo_spec_path = repo_root / "examples" / "vservo" / "resmgr.yaml"
        rm = spec_service.load_specification(vservo_spec_path)
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        # Compile all generated .c files
        c_files = [
            files["io_source"],
            files["devctl_source"],
            files["main_source"],
            files["handlers_source"],
            files["client_source"],
        ]
        
        mock_qnx_dir = repo_root / "mock_qnx"
        
        try:
            result = subprocess.run(
                [
                    "cc",
                    "-std=c99",
                    "-Wall", "-Wextra", "-Werror",
                    f"-I{tmp_path}",
                    f"-I{mock_qnx_dir}",
                    "-c", str(files["io_source"]),
                    "-c", str(files["devctl_source"]),
                    "-c", str(files["main_source"]),
                    "-c", str(files["handlers_source"]),
                    "-c", str(files["client_source"]),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            if result.returncode != 0:
                pytest.fail(f"Compilation failed:\n{result.stderr}")
                
        except subprocess.TimeoutExpired:
            pytest.fail("Compilation timed out")


class TestKVStoreCompilation:
    """C99 compilation tests for kvstore specification."""

    def test_kvstore_spec_loads(self, spec_service, repo_root):
        """Load kvstore specification."""
        kvstore_spec_path = repo_root / "examples" / "kvstore" / "resmgr.yaml"
        assert kvstore_spec_path.exists(), f"kvstore spec not found at {kvstore_spec_path}"
        
        rm = spec_service.load_specification(kvstore_spec_path)
        assert rm.name.value == "kvstore"

    def test_kvstore_generates_all_files(self, spec_service, repo_root, tmp_path):
        """Generate all files for kvstore."""
        kvstore_spec_path = repo_root / "examples" / "kvstore" / "resmgr.yaml"
        rm = spec_service.load_specification(kvstore_spec_path)
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        assert len(files) >= 8
        for file_path in files.values():
            assert file_path.exists()

    @pytest.mark.skipif(True, reason="Requires C compiler; skipped in CI")
    def test_kvstore_compiles_with_warnings_as_errors(self, spec_service, repo_root, tmp_path, has_c_compiler):
        """KVStore generated code compiles with -std=c99 -Wall -Wextra -Werror."""
        if not has_c_compiler:
            pytest.skip("No C compiler available")

        kvstore_spec_path = repo_root / "examples" / "kvstore" / "resmgr.yaml"
        rm = spec_service.load_specification(kvstore_spec_path)
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        # Compile all generated .c files
        c_files = [
            files["io_source"],
            files["devctl_source"],
            files["main_source"],
            files["handlers_source"],
            files["client_source"],
        ]
        
        mock_qnx_dir = repo_root / "mock_qnx"
        
        try:
            result = subprocess.run(
                [
                    "cc",
                    "-std=c99",
                    "-Wall", "-Wextra", "-Werror",
                    f"-I{tmp_path}",
                    f"-I{mock_qnx_dir}",
                    "-c", str(files["io_source"]),
                    "-c", str(files["devctl_source"]),
                    "-c", str(files["main_source"]),
                    "-c", str(files["handlers_source"]),
                    "-c", str(files["client_source"]),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            if result.returncode != 0:
                pytest.fail(f"Compilation failed:\n{result.stderr}")
                
        except subprocess.TimeoutExpired:
            pytest.fail("Compilation timed out")


class TestGeneratedHeaderIncludesValid:
    """Test that all generated #include paths are correct."""

    def test_gen_io_includes_sys_paths(self, spec_service, repo_root, tmp_path):
        """gen_io.c uses sys/ prefixed headers."""
        vservo_spec_path = repo_root / "examples" / "vservo" / "resmgr.yaml"
        rm = spec_service.load_specification(vservo_spec_path)
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        io_content = files["io_source"].read_text()
        # Must use <sys/...> not bare paths
        assert "#include <sys/iofunc.h>" in io_content
        assert "#include <sys/resmgr.h>" in io_content

    def test_gen_main_includes_sys_paths(self, spec_service, repo_root, tmp_path):
        """gen_main.c uses sys/ prefixed headers."""
        vservo_spec_path = repo_root / "examples" / "vservo" / "resmgr.yaml"
        rm = spec_service.load_specification(vservo_spec_path)
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        main_content = files["main_source"].read_text()
        assert "#include <sys/dispatch.h>" in main_content
        assert "#include <sys/iofunc.h>" in main_content
        assert "#include <sys/resmgr.h>" in main_content

    def test_gen_devctl_includes_sys_paths(self, spec_service, repo_root, tmp_path):
        """gen_devctl.c includes gen_resmgr.h which needs sys/ paths in gen_main.c."""
        vservo_spec_path = repo_root / "examples" / "vservo" / "resmgr.yaml"
        rm = spec_service.load_specification(vservo_spec_path)
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        # gen_devctl.c includes gen_resmgr.h (which uses iofunc types)
        devctl_content = files["devctl_source"].read_text()
        assert "#include \"gen_resmgr.h\"" in devctl_content
        
        # gen_resmgr.h declares the types used by gen_devctl.c
        resmgr_content = files["resmgr_header"].read_text()
        assert "iofunc_ocb_t" in resmgr_content
        assert "io_devctl_t" in resmgr_content
        
        # gen_main.c provides sys/ includes that gen_resmgr.h depends on
        main_content = files["main_source"].read_text()
        assert "#include <sys/iofunc.h>" in main_content
        assert "#include <sys/resmgr.h>" in main_content

    def test_client_sdk_includes_devctl(self, spec_service, repo_root, tmp_path):
        """Client SDK includes <devctl.h> for devctl function."""
        vservo_spec_path = repo_root / "examples" / "vservo" / "resmgr.yaml"
        rm = spec_service.load_specification(vservo_spec_path)
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        client_content = files["client_source"].read_text()
        assert "#include <devctl.h>" in client_content
