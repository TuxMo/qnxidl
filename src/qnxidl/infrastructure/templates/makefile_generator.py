"""Makefile generation service."""

from pathlib import Path
from qnxidl.domain.resource_manager.entities import ResourceManager


class MakefileGenerator:
    """Service for generating a QNX-native Makefile."""

    def __init__(self, resource_manager: ResourceManager) -> None:
        """Initialize generator."""
        self.rm = resource_manager

    def generate(self) -> str:
        """Generate Makefile content for a sourced QNX SDK."""
        rm_name = self.rm.name.value

        lines = [
            "# Generated Makefile for resource manager",
            f"# Resource: {rm_name}",
            "",
            f"NAME = {rm_name}",
            "QCC_TARGET ?= gcc_ntox86_64",
            "CC = qcc -V$(QCC_TARGET)",
            f"CFLAGS = -std=c99 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Werror -O2 -g",
            "CFLAGS += -I. -I$(QNX_TARGET)/usr/include",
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
            "# Object files",
            "OBJECTS = $(SOURCES:.c=.o)",
            "CLIENT_OBJECTS = $(CLIENT_SOURCES:.c=.o)",
            "",
            "# Targets",
            ".PHONY: all clean",
            "",
            f"all: $(NAME)_server lib$(NAME)_client.a",
            "",
            f"$(NAME)_server: $(OBJECTS)",
            "\t$(CC) $(CFLAGS) -o $@ $^",
            "",
            f"lib$(NAME)_client.a: $(CLIENT_OBJECTS)",
            "\tar rcs $@ $^",
            "",
            "%.o: %.c",
            "\t$(CC) $(CFLAGS) -c -o $@ $<",
            "",
            "clean:",
            f"\trm -f $(NAME)_server lib$(NAME)_client.a $(OBJECTS) $(CLIENT_OBJECTS)",
            "",
        ]

        return "\n".join(lines)
