"""
qnxidl: QNX 8.0 Resource Manager Interface Compiler

Generates idiomatic QNX 8.0 C99 resource manager scaffolding,
typed client SDKs, and automated verification suites from
declarative YAML specifications.
"""

__version__ = "0.1.0"

from qnxidl.cli import main

__all__ = ["main"]
