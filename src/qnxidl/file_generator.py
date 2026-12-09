"""
File generator for qnxidl.
Responsible for writing generated files to disk with safety checks.
"""

from pathlib import Path
from qnxidl.codegen import CodeGenerator
from qnxidl.ir import ResourceManagerIR


class FileGenerator:
    """Generates and writes C files to output directory."""

    def __init__(self, output_dir: Path, ir: ResourceManagerIR):
        self.output_dir = output_dir
        self.ir = ir
        self.gen = CodeGenerator()

    def generate_all(self) -> dict[str, Path]:
        """Generate all files and return mapping of filename to path."""
        self.output_dir.mkdir(parents=True, exist_ok=True)

        files = {
            "gen_protocol.h": self._write_file(
                "gen_protocol.h",
                self.gen.render_protocol_header(self.ir)
            ),
            "gen_resmgr.h": self._write_file(
                "gen_resmgr.h",
                self.gen.render_resmgr_header(self.ir)
            ),
            "gen_main.c": self._write_file(
                "gen_main.c",
                self.gen.render_main_server(self.ir)
            ),
            "gen_io.c": self._write_file(
                "gen_io.c",
                self.gen.render_io_handler(self.ir)
            ),
            "gen_devctl.c": self._write_file(
                "gen_devctl.c",
                self.gen.render_devctl_dispatcher(self.ir)
            ),
            "gen_client.h": self._write_file(
                f"{self.ir.name}_client.h",
                self.gen.render_client_sdk(self.ir)
            ),
            "gen_client.c": self._write_file(
                f"{self.ir.name}_client.c",
                self.gen.render_client_sdk_impl(self.ir)
            ),
            "gen_verify.c": self._write_file(
                f"{self.ir.name}_verify.c",
                self.gen.render_verify_suite(self.ir)
            ),
        }

        self._write_handlers_safe(files)
        return files

    def _write_file(self, filename: str, content: str) -> Path:
        """Write file, overwriting existing."""
        path = self.output_dir / filename
        path.write_text(content)
        return path

    def _write_handlers_safe(self, files: dict) -> Path:
        """Write handlers.c only if it doesn't exist."""
        path = self.output_dir / "handlers.h"
        if not path.exists():
            content = self.gen.render_handlers_stub(self.ir)
            path.write_text(content)
        return path
