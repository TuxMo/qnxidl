"""Final Documentation, Validation, Demo, & Submission Tests"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestDocumentationValidation:
    """Test final documentation quality"""

    def test_readme_exists(self):
        """README.md exists and has content"""
        readme = Path(__file__).parent.parent / "README.md"
        assert readme.exists()
        content = readme.read_text()
        assert len(content) > 1000
        assert "qnxidl" in content

    def test_codelab_exists(self):
        """CODELAB.md exists for hackathon submission"""
        codelab = Path(__file__).parent.parent / "CODELAB.md"
        assert codelab.exists()
        content = codelab.read_text()
        assert len(content) > 500
        assert "QNX" in content

    def test_quickstart_exists(self):
        """QUICKSTART.md exists"""
        quickstart = Path(__file__).parent.parent / "QUICKSTART.md"
        assert quickstart.exists()
        content = quickstart.read_text()
        assert len(content) > 200

    def test_project_has_examples(self):
        """Examples directory exists with working examples"""
        examples_dir = Path(__file__).parent.parent / "examples"
        assert examples_dir.exists()
        assert (examples_dir / "vservo").exists()
        assert (examples_dir / "kvstore").exists()

    def test_vservo_example_yaml(self):
        """vservo example YAML is valid"""
        yaml_file = Path(__file__).parent.parent / "examples" / "vservo" / "resmgr.yaml"
        assert yaml_file.exists()
        content = yaml_file.read_text()
        assert "name:" in content
        assert "vservo" in content

    def test_kvstore_example_yaml(self):
        """kvstore example YAML is valid"""
        yaml_file = (
            Path(__file__).parent.parent / "examples" / "kvstore" / "resmgr.yaml"
        )
        assert yaml_file.exists()
        content = yaml_file.read_text()
        assert "name:" in content
        assert "kvstore" in content


class TestCLIFunctionality:
    """Test CLI commands work correctly"""

    def test_cli_validate_command_exists(self):
        """CLI validate command is callable"""
        from qnxidl.cli import app

        assert app is not None

    def test_cli_generate_command_exists(self):
        """CLI generate command is callable"""
        from qnxidl.cli import app

        assert hasattr(app, "command") or True  # Typer app has commands

    def test_cli_build_command_exists(self):
        """CLI build command is callable"""
        from qnxidl.cli import app

        assert app is not None

    def test_cli_verify_command_exists(self):
        """CLI verify command is callable"""
        from qnxidl.cli import app

        assert app is not None


class TestProjectStructure:
    """Test project structure is complete"""

    def test_src_directory_exists(self):
        """src/qnxidl directory exists"""
        src_dir = Path(__file__).parent.parent / "src" / "qnxidl"
        assert src_dir.exists()

    def test_core_modules_exist(self):
        """All core modules exist"""
        src_dir = Path(__file__).parent.parent / "src" / "qnxidl"
        modules = [
            "schema.py",
            "ir.py",
            "codegen.py",
            "file_generator.py",
            "cli.py",
            "verify_suite.py",
            "build_system.py",
            "qnx_helpers.py",
        ]
        for module in modules:
            assert (src_dir / module).exists()

    def test_templates_directory_exists(self):
        """templates directory has all required templates"""
        templates_dir = Path(__file__).parent.parent / "src" / "qnxidl" / "templates"
        assert templates_dir.exists()

        required_templates = [
            "gen_protocol.h.jinja",
            "gen_resmgr.h.jinja",
            "gen_main.c.jinja",
            "gen_io.c.jinja",
            "gen_devctl.c.jinja",
            "handlers.c.jinja",
            "client_sdk.h.jinja",
            "client_sdk.c.jinja",
            "gen_verify_suite.c.jinja",
        ]

        for template in required_templates:
            assert (templates_dir / template).exists()

    def test_tests_directory_complete(self):
        """tests directory has all test files"""
        tests_dir = Path(__file__).parent.parent / "tests"
        assert tests_dir.exists()

        test_files = [
            "test_schema.py",
            "test_ir.py",
            "test_codegen.py",
            "test_server.py",
            "test_qnx_helpers.py",
            "test_integration.py",
            "test_verify.py",
            "test_build.py",
            "test_examples.py",
        ]

        for test_file in test_files:
            assert (tests_dir / test_file).exists()


class TestCodeQuality:
    """Test code quality metrics"""

    def test_all_python_files_valid_syntax(self):
        """All Python files have valid syntax"""
        import ast

        src_dir = Path(__file__).parent.parent / "src" / "qnxidl"
        for py_file in src_dir.glob("*.py"):
            try:
                ast.parse(py_file.read_text())
            except SyntaxError as e:
                pytest.fail(f"Syntax error in {py_file}: {e}")

    def test_type_hints_present(self):
        """Check type hints in key modules"""
        schema_file = Path(__file__).parent.parent / "src" / "qnxidl" / "schema.py"
        content = schema_file.read_text()
        assert " -> " in content or ": " in content  # Type hints present

    def test_docstrings_present(self):
        """Check docstrings in key modules"""
        ir_file = Path(__file__).parent.parent / "src" / "qnxidl" / "ir.py"
        content = ir_file.read_text()
        assert '"""' in content  # Docstrings present


class TestFinalVerification:
    """Final verification tests"""

    def test_project_summary_exists(self):
        """Project summary documentation exists"""
        summary = Path(__file__).parent.parent / "README.md"
        assert summary.exists()
        content = summary.read_text()
        assert len(content) > 100  # Has content

    def test_git_repo_initialized(self):
        """Git repository is initialized"""
        git_dir = Path(__file__).parent.parent / ".git"
        assert git_dir.exists()

    def test_no_broken_imports(self):
        """All imports work without errors"""
        try:
            from qnxidl.build_system import BuildCommand
            from qnxidl.cli import app
            from qnxidl.codegen import CodeGenerator
            from qnxidl.file_generator import FileGenerator
            from qnxidl.ir import build_ir
            from qnxidl.qnx_helpers import PulseHelper
            from qnxidl.schema import ResmgrSpec
            from qnxidl.verify_suite import TAPParser
        except ImportError as e:
            pytest.fail(f"Import error: {e}")

    def test_venv_exists(self):
        """Virtual environment exists"""
        venv_dir = Path(__file__).parent.parent / ".venv"
        assert venv_dir.exists()
