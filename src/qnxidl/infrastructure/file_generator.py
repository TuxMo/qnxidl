"""
Infrastructure: File orchestration for complete code generation.

Coordinates all generators to produce the full output directory structure.
"""

from pathlib import Path
from typing import Dict
from qnxidl.domain.resource_manager.entities import ResourceManager
from qnxidl.infrastructure.templates.generators import (
    ProtocolHeaderGenerator,
    DevCtlGeneratorService,
    MainProgramGenerator,
    HandlersGenerator,
    IOGeneratorService,
    ResmgrHeaderGenerator,
    ClientSDKGenerator,
)
from qnxidl.infrastructure.templates.makefile_generator import MakefileGenerator
from qnxidl.infrastructure.file_strategy import HandlersFileStrategy


class FileGenerator:
    """
    Orchestrator for complete code generation.
    
    Generates all required C files and headers following QNX conventions.
    """
    
    def __init__(self, resource_manager: ResourceManager, output_dir: Path) -> None:
        """
        Initialize file generator.
        
        Args:
            resource_manager: Domain entity specification
            output_dir: Directory where files will be written
        """
        self.rm = resource_manager
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_all(self) -> Dict[str, Path]:
        """
        Generate all files for the resource manager.
        
        Returns:
            Dictionary mapping file types to their paths
        """
        rm_name = self.rm.name.value
        files = {}

        # Generate protocol header
        gen_proto = ProtocolHeaderGenerator(self.rm)
        proto_file = self.output_dir / f"gen_{rm_name}_protocol.h"
        proto_file.write_text(gen_proto.generate())
        files["protocol_header"] = proto_file

        # Generate resmgr header
        gen_resmgr = ResmgrHeaderGenerator(self.rm)
        resmgr_file = self.output_dir / f"gen_{rm_name}_resmgr.h"
        resmgr_file.write_text(gen_resmgr.generate())
        files["resmgr_header"] = resmgr_file

        # Generate IO callbacks
        gen_io = IOGeneratorService(self.rm)
        io_file = self.output_dir / "gen_io.c"
        io_file.write_text(gen_io.generate())
        files["io_source"] = io_file

        # Generate devctl dispatcher
        gen_devctl = DevCtlGeneratorService(self.rm)
        devctl_file = self.output_dir / "gen_devctl.c"
        devctl_file.write_text(gen_devctl.generate())
        files["devctl_source"] = devctl_file

        # Generate main program
        gen_main = MainProgramGenerator(self.rm)
        main_file = self.output_dir / "gen_main.c"
        main_file.write_text(gen_main.generate())
        files["main_source"] = main_file

        # Generate handlers (with write-if-missing strategy)
        handlers_strategy = HandlersFileStrategy(self.rm, self.output_dir)
        handlers_h, handlers_c = handlers_strategy.generate()
        files["handlers_header"] = handlers_h
        files["handlers_source"] = handlers_c

        # Generate client SDK
        gen_client = ClientSDKGenerator(self.rm)
        client_h = self.output_dir / f"{rm_name}_client.h"
        client_c = self.output_dir / f"{rm_name}_client.c"
        client_h.write_text(gen_client.generate_header())
        client_c.write_text(gen_client.generate_source())
        files["client_header"] = client_h
        files["client_source"] = client_c

        # Generate Makefile (always regenerated)
        gen_makefile = MakefileGenerator(self.rm)
        makefile = self.output_dir / "Makefile"
        makefile.write_text(gen_makefile.generate(mock_mode=False))
        files["makefile"] = makefile

        return files
