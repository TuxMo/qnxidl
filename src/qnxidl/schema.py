"""
Schema models for resmgr.yaml specifications using Pydantic v2.
Defines the declarative interface for QNX resource managers.
"""

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

# C99 reserved keywords
C_RESERVED_KEYWORDS = {
    "auto",
    "break",
    "case",
    "char",
    "const",
    "continue",
    "default",
    "do",
    "double",
    "else",
    "enum",
    "extern",
    "float",
    "for",
    "goto",
    "if",
    "inline",
    "int",
    "long",
    "register",
    "restrict",
    "return",
    "short",
    "signed",
    "sizeof",
    "static",
    "struct",
    "switch",
    "typedef",
    "union",
    "unsigned",
    "void",
    "volatile",
    "while",
    "_Bool",
    "_Complex",
    "_Imaginary",
    "_Pragma",
    "_Noreturn",
    "_Thread_local",
    "_Alignas",
    "_Alignof",
    "_Atomic",
    "_Generic",
    "_Static_assert",
}


class RuntimeConfig(BaseModel):
    """Runtime configuration for the resource manager."""

    concurrency: Literal["single", "thread_pool"] = Field(
        default="thread_pool",
        description='Concurrency model: "single" for dispatch_block() or "thread_pool"',
    )
    thread_pool: dict[str, int] | None = Field(
        default=None,
        description="Thread pool parameters: lo_water, hi_water, increment, maximum",
    )
    daemonize: bool = Field(
        default=False, description="Enable procmgr_daemon() on startup"
    )
    slog2: dict | None = Field(
        default=None,
        description='slog2 config: buffer_name, verbosity ("DEBUG"|"INFO"|"WARN"|"ERROR")',
    )

    @model_validator(mode="after")
    def validate_thread_pool_config(self) -> "RuntimeConfig":
        if self.concurrency == "thread_pool" and self.thread_pool:
            required_keys = {"lo_water", "hi_water", "increment", "maximum"}
            missing = required_keys - set(self.thread_pool.keys())
            if missing:
                raise ValueError(
                    f"thread_pool config missing keys: {missing} when concurrency='thread_pool'"
                )
        return self


class OCBField(BaseModel):
    """Field definition for per-open context block (OCB)."""

    name: str = Field(description="Field name (valid C identifier)")
    type: str = Field(description="C type (int32_t, uint32_t, bool, etc.)")

    @field_validator("name")
    @classmethod
    def validate_c_identifier(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", v):
            raise ValueError(f"'{v}' is not a valid C identifier")
        if v in {"_Pragma", "restricted", "interrupt"}:
            raise ValueError(f"'{v}' is a reserved C keyword")
        return v


class CustomType(BaseModel):
    """Custom struct type definition."""

    name: str = Field(description="Type name (e.g., ServoConfig)")
    fields: list[OCBField] = Field(description="Struct fields")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", v):
            raise ValueError(f"Type name '{v}' is not a valid C identifier")
        return v


class IOConfig(BaseModel):
    """I/O read/write configuration."""

    read: dict | None = Field(default=None)
    write: dict | None = Field(default=None)

    @model_validator(mode="after")
    def validate_io_config(self) -> "IOConfig":
        if self.read:
            mode = self.read.get("mode", "immediate")
            if mode not in {"none", "immediate", "blocking_queue"}:
                raise ValueError(
                    f"read mode must be 'none', 'immediate', or 'blocking_queue', got '{mode}'"
                )
        return self


class PulseConfig(BaseModel):
    """Periodic timer/pulse configuration."""

    name: str = Field(description="Pulse name (valid C identifier)")
    period_ms: int = Field(gt=0, description="Period in milliseconds")


class DevCtlCommand(BaseModel):
    """devctl command specification."""

    name: str = Field(description="Command name (valid C identifier)")
    direction: Literal["none", "in", "out", "inout"] = Field(
        description='Direction: "none" (__DION), "in" (__DIOT), "out" (__DIOF), "inout" (__DIOTF)'
    )
    in_type: str | None = Field(default=None, description="Input struct type name")
    out_type: str | None = Field(default=None, description="Output struct type name")

    @model_validator(mode="after")
    def validate_devctl(self) -> "DevCtlCommand":
        if self.direction == "in" and not self.in_type:
            raise ValueError("'in_type' required when direction='in'")
        if self.direction == "out" and not self.out_type:
            raise ValueError("'out_type' required when direction='out'")
        if self.direction == "inout" and (not self.in_type or not self.out_type):
            raise ValueError(
                "both 'in_type' and 'out_type' required when direction='inout'"
            )
        if self.direction == "none" and (self.in_type or self.out_type):
            raise ValueError("no types allowed when direction='none'")
        return self


class ResmgrSpec(BaseModel):
    """Complete resource manager specification."""

    version: int = Field(default=1, description="Schema version")
    name: str = Field(
        description="Resource manager name (valid C identifier, becomes binary name)"
    )
    mount_path: str = Field(description="Mount path (must start with /dev/)")
    permissions: str = Field(
        default="0666", description="Mount permissions (octal string)"
    )
    description: str = Field(default="", description="Device description")

    runtime: RuntimeConfig = Field(default_factory=RuntimeConfig)
    ocb: dict | None = Field(
        default=None, description="Per-open context fields { fields: [...] }"
    )
    device_state: dict | None = Field(
        default=None, description="Global device state fields { fields: [...] }"
    )
    io: IOConfig = Field(default_factory=IOConfig)
    pulses: list[PulseConfig] = Field(default_factory=list)
    types: dict[str, dict] = Field(default_factory=dict)
    devctls: list[DevCtlCommand] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", v):
            raise ValueError(f"name '{v}' is not a valid C identifier")
        if v in C_RESERVED_KEYWORDS:
            raise ValueError(f"name '{v}' is a reserved C keyword")
        return v

    @field_validator("mount_path")
    @classmethod
    def validate_mount_path(cls, v: str) -> str:
        if not v.startswith("/dev/"):
            raise ValueError(f"mount_path must start with '/dev/', got '{v}'")
        if not re.match(r"^/dev/[a-zA-Z0-9_/-]+$", v):
            raise ValueError(f"mount_path contains invalid characters: '{v}'")
        return v

    @model_validator(mode="after")
    def validate_devctl_references(self) -> "ResmgrSpec":
        """Ensure all referenced types in devctls are defined."""
        type_names = set(self.types.keys())

        for devctl in self.devctls:
            if devctl.in_type and devctl.in_type not in type_names:
                raise ValueError(
                    f"devctl '{devctl.name}': in_type '{devctl.in_type}' not defined in types"
                )
            if devctl.out_type and devctl.out_type not in type_names:
                raise ValueError(
                    f"devctl '{devctl.name}': out_type '{devctl.out_type}' not defined in types"
                )

        return self

    @model_validator(mode="after")
    def validate_blocking_queue_concurrency(self) -> "ResmgrSpec":
        """Warn if blocking_queue used with single-threaded mode."""
        if (
            self.io.read
            and self.io.read.get("mode") == "blocking_queue"
            and self.runtime.concurrency == "single"
        ):
            raise ValueError(
                "blocking_queue read mode requires concurrency='thread_pool' to avoid deadlock"
            )
        return self
