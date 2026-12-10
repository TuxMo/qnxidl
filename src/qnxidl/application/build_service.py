"""Build service: orchestrates compilation."""

import subprocess  # nosec B404
from pathlib import Path

from qnxidl.domain.resource_manager.entities import ResourceManager
from qnxidl.infrastructure.templates.makefile_generator import MakefileGenerator


class BuildService:
    """
    Service for building compiled resource managers.

    Supports both mock (host) and QNX native builds.
    """

    def __init__(self, resource_manager: ResourceManager, output_dir: Path) -> None:
        """
        Initialize build service.

        Args:
            resource_manager: Domain entity specification
            output_dir: Directory containing generated files
        """
        self.rm = resource_manager
        self.output_dir = Path(output_dir)

    def build(self, verbose: bool = False) -> bool:
        """
        Build the resource manager.

        Args:
            verbose: Print compiler output if True

        Returns:
            True if build succeeded, False otherwise
        """
        # Generate Makefile
        gen = MakefileGenerator(self.rm)
        makefile_content = gen.generate()

        makefile_path = self.output_dir / "Makefile"
        makefile_path.write_text(makefile_content)

        command = ["make", "-C", str(self.output_dir)]

        # Run make
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=120,
                check=False,
            )  # nosec B603

            if verbose or result.returncode != 0:
                if result.stdout:
                    print(result.stdout)
                if result.stderr:
                    print(result.stderr)

        except subprocess.TimeoutExpired:
            if verbose:
                print("Build timed out after 120 seconds")
            return False
        except FileNotFoundError:
            if verbose:
                print("make command not found")
            return False
        else:
            return result.returncode == 0
