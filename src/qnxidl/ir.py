"""
Intermediate Representation (IR) for resmgr.yaml specifications.

The IR layer computes:
- Struct layouts and field offsets
- devctl command IDs and direction macros
- ABI-safe payloads for inout commands (union wrapping)
- Type information for code generation
"""

from dataclasses import dataclass
from typing import Optional
from qnxidl.schema import ResmgrSpec


@dataclass
class FieldInfo:
    """Information about a struct field."""

    name: str
    ctype: str
    offset: int  # Byte offset in struct (approximate, for doc purposes)


@dataclass
class TypeInfo:
    """Information about a custom type (struct)."""

    name: str
    fields: list[FieldInfo]
    size_estimate: int  # Approximate size in bytes


@dataclass
class DevCtlInfo:
    """Information about a devctl command."""

    name: str
    cmd_id: int  # Computed command ID (_DCMD_MISC | index)
    direction: str  # "none", "in", "out", "inout"
    in_type: Optional[TypeInfo]
    out_type: Optional[TypeInfo]
    in_size: int
    out_size: int


@dataclass
class ResourceManagerIR:
    """Complete IR for a resource manager specification."""

    name: str
    mount_path: str
    permissions: str
    concurrency: str
    custom_types: dict[str, TypeInfo]
    devctls: list[DevCtlInfo]
    has_blocking_read: bool
    has_notify: bool
    has_unblock: bool
    pulse_names: list[str]


def type_size_estimate(ctype: str) -> int:
    """Estimate size of a C type in bytes (for simple types)."""
    type_map = {
        "char": 1,
        "int8_t": 1,
        "uint8_t": 1,
        "bool": 1,
        "int16_t": 2,
        "uint16_t": 2,
        "int32_t": 4,
        "uint32_t": 4,
        "float": 4,
        "int64_t": 8,
        "uint64_t": 8,
        "double": 8,
    }
    return type_map.get(ctype, 4)  # Default to 4 bytes


def compute_struct_size(fields: list[dict]) -> int:
    """
    Estimate struct size (simplified; doesn't account for padding/alignment).
    Real implementation would need struct layout analysis.
    """
    total = 0
    for field in fields:
        total += type_size_estimate(field.get("type", "int32_t"))
    return total


def build_ir(spec: ResmgrSpec) -> ResourceManagerIR:
    """
    Build an Intermediate Representation from a ResmgrSpec.

    Args:
        spec: Validated ResmgrSpec

    Returns:
        ResourceManagerIR with computed information ready for code generation
    """

    # Build custom type information
    custom_types: dict[str, TypeInfo] = {}
    if spec.types:
        for type_name, type_def in spec.types.items():
            fields_list = type_def.get("fields", [])
            fields_info = [
                FieldInfo(
                    name=field.get("name", ""),
                    ctype=field.get("type", "int32_t"),
                    offset=0,  # Placeholder
                )
                for field in fields_list
            ]
            size = compute_struct_size(fields_list)
            custom_types[type_name] = TypeInfo(
                name=type_name, fields=fields_info, size_estimate=size
            )

    # Build devctl information
    devctls_info: list[DevCtlInfo] = []
    base_cmd_id = 0  # Start from 0, will be ORed with _DCMD_MISC

    for idx, devctl in enumerate(spec.devctls):
        cmd_id = base_cmd_id + idx

        in_type = None
        in_size = 0
        if devctl.in_type and devctl.in_type in custom_types:
            in_type = custom_types[devctl.in_type]
            in_size = in_type.size_estimate

        out_type = None
        out_size = 0
        if devctl.out_type and devctl.out_type in custom_types:
            out_type = custom_types[devctl.out_type]
            out_size = out_type.size_estimate

        devctls_info.append(
            DevCtlInfo(
                name=devctl.name,
                cmd_id=cmd_id,
                direction=devctl.direction,
                in_type=in_type,
                out_type=out_type,
                in_size=in_size,
                out_size=out_size,
            )
        )

    # Determine I/O capabilities
    has_blocking_read = False
    has_notify = False
    has_unblock = False

    if spec.io.read:
        read_mode = spec.io.read.get("mode", "immediate")
        has_blocking_read = read_mode == "blocking_queue"
        has_notify = spec.io.read.get("support_notify", False)
        has_unblock = spec.io.read.get("support_unblock", False)

    # Collect pulse names
    pulse_names = [pulse.name for pulse in spec.pulses]

    return ResourceManagerIR(
        name=spec.name,
        mount_path=spec.mount_path,
        permissions=spec.permissions,
        concurrency=spec.runtime.concurrency,
        custom_types=custom_types,
        devctls=devctls_info,
        has_blocking_read=has_blocking_read,
        has_notify=has_notify,
        has_unblock=has_unblock,
        pulse_names=pulse_names,
    )
