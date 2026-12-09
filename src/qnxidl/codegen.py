"""
Code generation engine for qnxidl using Jinja2.
Responsible for rendering C source from IR and templates.
"""

from pathlib import Path
from jinja2 import Environment, PackageLoader, select_autoescape
from qnxidl.ir import ResourceManagerIR


class CodeGenerator:
    """
    Generates C source files from resource manager IR.
    Uses Jinja2 templates for clean separation of concerns.
    """

    def __init__(self):
        self.env = Environment(
            loader=PackageLoader("qnxidl", "templates"),
            autoescape=select_autoescape(["h", "c"]),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def render_protocol_header(self, ir: ResourceManagerIR) -> str:
        """Generate gen_protocol.h with struct definitions and macros."""
        template = self.env.get_template("gen_protocol.h.jinja")
        return template.render(ir=ir)

    def render_devctl_dispatcher(self, ir: ResourceManagerIR) -> str:
        """Generate gen_devctl.c with command dispatcher logic."""
        template = self.env.get_template("gen_devctl.c.jinja")
        return template.render(ir=ir)

    def render_client_sdk(self, ir: ResourceManagerIR) -> str:
        """Generate typed client SDK header."""
        template = self.env.get_template("client_sdk.h.jinja")
        return template.render(ir=ir)

    def render_client_sdk_impl(self, ir: ResourceManagerIR) -> str:
        """Generate typed client SDK implementation."""
        template = self.env.get_template("client_sdk.c.jinja")
        return template.render(ir=ir)

    def render_main_server(self, ir: ResourceManagerIR) -> str:
        """Generate gen_main.c with dispatcher setup."""
        template = self.env.get_template("gen_main.c.jinja")
        return template.render(ir=ir)

    def render_io_handler(self, ir: ResourceManagerIR) -> str:
        """Generate gen_io.c with I/O operations."""
        template = self.env.get_template("gen_io.c.jinja")
        return template.render(ir=ir)

    def render_resmgr_header(self, ir: ResourceManagerIR) -> str:
        """Generate gen_resmgr.h with OCB and attribute definitions."""
        template = self.env.get_template("gen_resmgr.h.jinja")
        return template.render(ir=ir)

    def render_handlers_stub(self, ir: ResourceManagerIR) -> str:
        """Generate handlers.c stub for user implementation."""
        template = self.env.get_template("handlers.c.jinja")
        return template.render(ir=ir)

    def render_verify_suite(self, ir: ResourceManagerIR) -> str:
        """Generate verification test suite."""
        template = self.env.get_template("gen_verify_suite.c.jinja")
        return template.render(ir=ir)
