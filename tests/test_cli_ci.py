"""CLI coverage tests."""

from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner

from qnxidl.cli import app


runner = CliRunner()


def test_validate_command_success():
    result = runner.invoke(
        app,
        ["validate", "examples/kvstore/resmgr.yaml"],
    )
    assert result.exit_code == 0
    assert "Specification 'kvstore' is valid" in result.stdout


def test_generate_command_success(tmp_path: Path):
    result = runner.invoke(
        app,
        [
            "generate",
            "examples/kvstore/resmgr.yaml",
            "-o",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 0
    assert "Code generation complete" in result.stdout
    assert (tmp_path / "resmgr.yaml").exists()


def test_verify_local_placeholder():
    result = runner.invoke(app, ["verify", ".", "--local"])
    assert result.exit_code == 0
    assert "Running verification suite locally" in result.stdout


def test_verify_requires_target():
    result = runner.invoke(app, ["verify", "."])
    assert result.exit_code == 1


def test_build_command_success(tmp_path: Path):
    spec = Path("examples/kvstore/resmgr.yaml")
    runner.invoke(
        app,
        ["generate", str(spec), "-o", str(tmp_path)],
    )
    with patch(
        "qnxidl.cli.BuildService.build",
        return_value=True,
    ):
        result = runner.invoke(app, ["build", str(tmp_path)])
    assert result.exit_code == 0
    assert "Build succeeded" in result.stdout
