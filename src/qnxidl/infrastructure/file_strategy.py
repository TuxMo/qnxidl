"""
Infrastructure: Handlers file generation strategy.

Implements the write-if-missing pattern:
- handlers.h is ALWAYS regenerated (contains function prototypes)
- handlers.c is generated ONLY if it doesn't exist (user-editable implementation)
"""

from pathlib import Path
from typing import Tuple
from qnxidl.domain.resource_manager.entities import ResourceManager
from qnxidl.infrastructure.templates.generators import HandlersGenerator


class HandlersFileStrategy:
    """
    Strategy for generating handlers.h and handlers.c files.
    
    Implements critical pattern:
    - handlers.h: Always regenerated (function prototypes)
    - handlers.c: Generated only if missing (user-editable stubs)
    
    This prevents losing user-written handler implementations on regeneration.
    """
    
    def __init__(self, resource_manager: ResourceManager, output_dir: Path) -> None:
        """
        Initialize strategy.
        
        Args:
            resource_manager: Domain entity with devctl commands
            output_dir: Directory where files will be written
        """
        self.rm = resource_manager
        self.output_dir = Path(output_dir)
        self.generator = HandlersGenerator(resource_manager)
    
    def generate(self) -> Tuple[Path, Path]:
        """
        Generate handlers.h and handlers.c files.
        
        Returns:
            Tuple of (handlers_h_path, handlers_c_path)
            
        Behavior:
        - handlers.h: Always written (contains function prototypes)
        - handlers.c: Written only if it doesn't exist (preserves user code)
        """
        # Always generate and write handlers.h
        handlers_h_path = self.output_dir / "handlers.h"
        handlers_h_content = self.generator.generate_header()
        handlers_h_path.write_text(handlers_h_content)
        
        # Generate handlers.c but only write if it doesn't exist
        handlers_c_path = self.output_dir / "handlers.c"
        if not handlers_c_path.exists():
            handlers_c_content = self.generator.generate_stub()
            handlers_c_path.write_text(handlers_c_content)
        
        return handlers_h_path, handlers_c_path
