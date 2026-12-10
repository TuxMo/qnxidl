"""Application layer: Orchestration services for specifications and code generation."""

from pathlib import Path

from yaml import safe_load

from qnxidl.domain.resource_manager.entities import (
    ResourceManager,
    ResourceManagerFactory,
)


class SpecificationService:
    """
    Service for loading and processing YAML specifications.

    Bridges YAML files to domain entities.
    """

    def load_specification(self, spec_path: Path) -> ResourceManager:
        """
        Load a resource manager specification from YAML.

        Args:
            spec_path: Path to resmgr.yaml file

        Returns:
            ResourceManager domain entity

        Raises:
            FileNotFoundError: If spec file doesn't exist
            ValueError: If spec is invalid
        """
        spec_path = Path(spec_path)

        if not spec_path.exists():
            raise FileNotFoundError(f"Specification file not found: {spec_path}")

        with open(spec_path, "r") as f:
            spec_dict = safe_load(f)

        if not spec_dict:
            raise ValueError(f"Empty specification file: {spec_path}")

        factory = ResourceManagerFactory()
        return factory.from_spec(spec_dict)
