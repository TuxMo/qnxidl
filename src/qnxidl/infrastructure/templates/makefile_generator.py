"""Makefile generation service."""

from pathlib import Path
from qnxidl.domain.resource_manager.entities import ResourceManager


class MakefileGenerator:
    """
    Service for generating Makefile for compiled resources.
    
    Supports both mock (for host testing) and QNX native compilation.
    """

    def __init__(self, resource_manager: ResourceManager) -> None:
        """Initialize generator."""
        self.rm = resource_manager

    def generate(self, mock_mode: bool = False) -> str:
        """
        Generate Makefile content.

        Args:
            mock_mode: If True, use mock_qnx headers and host compiler

        Returns:
            Makefile content as string
        """
        rm_name = self.rm.name.value
        rm_upper = rm_name.upper()

        compiler = "cc" if mock_mode else "qcc"
        
        # Determine include paths
        if mock_mode:
            include_paths = "-I. -I$(MOCK_QNX_DIR)"
            mock_note = "\n# Mock mode: testing against mock_qnx headers\nMOCK_QNX_DIR ?= ../mock_qnx"
        else:
            include_paths = "-I. $(QNX_HOST)/target/qnx8/usr/include"
            mock_note = ""

        lines = [
            "# Generated Makefile for resource manager",
            f"# Resource: {rm_name}",
            "",
            f"NAME = {rm_name}",
            f"CC ?= {compiler}",
            f"CFLAGS = -std=c99 -Wall -Wextra -Werror -O2 -g",
            f"CFLAGS += {include_paths}",
            mock_note,
            "",
            "# Source files",
            "SOURCES = \\",
            "\tgen_main.c \\",
            "\tgen_io.c \\",
            "\tgen_devctl.c \\",
            "\thandlers.c",
            "",
            "CLIENT_SOURCES = \\",
            f"\t{rm_name}_client.c",
            "",
            "VERIFY_SOURCES = \\",
            f"\tgen_{rm_name}_verify.c \\",
            f"\t{rm_name}_client.c",
            "",
            "# Object files",
            "OBJECTS = $(SOURCES:.c=.o)",
            "CLIENT_OBJECTS = $(CLIENT_SOURCES:.c=.o)",
            "VERIFY_OBJECTS = $(VERIFY_SOURCES:.c=.o)",
            "",
            "# Targets",
            ".PHONY: all clean",
            "",
            f"all: $(NAME)_server lib$(NAME)_client.a $(NAME)_verify",
            "",
            f"$(NAME)_server: $(OBJECTS)",
            "\t$(CC) $(CFLAGS) -o $@ $^",
            "",
            f"lib$(NAME)_client.a: $(CLIENT_OBJECTS)",
            "\tar rcs $@ $^",
            "",
            f"$(NAME)_verify: $(VERIFY_OBJECTS)",
            "\t$(CC) $(CFLAGS) -o $@ $^",
            "",
            "%.o: %.c",
            "\t$(CC) $(CFLAGS) -c -o $@ $<",
            "",
            "clean:",
            f"\trm -f $(NAME)_server lib$(NAME)_client.a $(NAME)_verify $(OBJECTS) $(CLIENT_OBJECTS) $(VERIFY_OBJECTS)",
            "",
        ]

        return "\n".join(lines)
