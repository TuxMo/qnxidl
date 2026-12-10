"""Real QNX SDP compilation tests."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from qnxidl.application.services import SpecificationService
from qnxidl.infrastructure.file_generator import FileGenerator


@pytest.fixture
def qnx_container():
    """Return the configured private QNX image and persisted state."""
    image = os.environ.get("QNXIDL_QNX_IMAGE")
    if not image:
        pytest.skip("Set QNXIDL_QNX_IMAGE to run real QNX SDP compilation tests")
    if not shutil.which("docker"):
        pytest.skip("Docker is not available")

    license_dir = Path(
        os.environ.get("QNXIDL_QNX_LICENSE_DIR", Path.home() / ".qnx")
    ).expanduser()
    if not license_dir.is_dir():
        pytest.skip("A host ~/.qnx activation directory is required")

    sdp_dir = Path(
        os.environ.get("QNXIDL_QNX_SDP_DIR", Path.cwd() / ".qnx-sdp")
    ).expanduser()
    if not (sdp_dir / "qnxsdp-env.sh").is_file():
        pytest.skip("The persistent QNX SDP directory is not initialized")

    return image, license_dir, sdp_dir


@pytest.mark.parametrize("example_name", ["kvstore", "vservo"])
def test_generated_resource_manager_compiles_with_real_qnx(example_name, qnx_container):
    """Compile every generated C source with the private QNX SDP 8 image."""
    image, license_dir, sdp_dir = qnx_container
    repository = Path(__file__).resolve().parents[2]
    spec_path = repository / "examples" / example_name / "resmgr.yaml"

    resource_manager = SpecificationService().load_specification(spec_path)
    build_root = repository / "build-qnx-tests"
    build_root.mkdir(exist_ok=True)
    tmp_path = Path(tempfile.mkdtemp(prefix=f"{example_name}-", dir=build_root))

    try:
        FileGenerator(resource_manager, tmp_path).generate_all()
        result = subprocess.run(
            [
                "docker",
                "run",
                "--rm",
                "--platform",
                "linux/amd64",
                "-v",
                f"{license_dir}:/root/.qnx",
                "-v",
                f"{sdp_dir}:/opt/qnx800:ro",
                "-v",
                f"{tmp_path}:/workspace:rw",
                image,
                "make",
                "-C",
                "/workspace",
            ],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
    finally:
        shutil.rmtree(tmp_path)

    assert result.returncode == 0, (
        f"Real QNX compilation failed for {example_name}:\n"
        f"{result.stdout}\n{result.stderr}"
    )
