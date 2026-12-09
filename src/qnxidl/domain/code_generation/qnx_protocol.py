"""
Domain services for QNX devctl protocol generation.

Handles correct macro generation, payload definitions, and C99 compliance.
"""

from typing import Optional, Tuple
from qnxidl.domain.resource_manager.entities import DevCtlCommand
from qnxidl.domain.resource_manager.value_objects import CType


class QNXDevCtlMacroGenerator:
    """
    Service for generating correct QNX devctl macro definitions.
    
    Enforces QNX 8.0 conventions:
    - __DION(cls, cmd) for none direction
    - __DIOT(cls, cmd, type) for in direction (passes type name, not sizeof)
    - __DIOF(cls, cmd, type) for out direction
    - __DIOTF(cls, cmd, type) for inout direction (passes payload struct type)
    - Never uses sizeof(struct { })
    """
    
    def __init__(self, resource_manager_name: str) -> None:
        """Initialize generator for a resource manager."""
        self.rm_name = resource_manager_name
        self.rm_name_upper = resource_manager_name.upper()
        # First character of resource manager name for QNX devctl class
        self.devctl_class = resource_manager_name[0].upper()
    
    def generate_base_macro(self) -> str:
        """
        Generate _DCMD_<NAME> base macro.
        
        QNX convention: _DCMD_MISC = __DIOT('M', 0, 0)
        For custom resource managers, use first letter of name.
        
        Returns:
            Complete #define statement
        """
        return f"#define _DCMD_{self.rm_name_upper} __DIOT('{self.devctl_class}', 0, 0)"
    
    def generate_command_macro(self, cmd: DevCtlCommand) -> Tuple[str, str]:
        """
        Generate DCMD_<NAME>_<CMD> macro for a command.
        
        Args:
            cmd: DevCtlCommand entity
            
        Returns:
            Tuple of (macro_name, macro_definition)
        """
        macro_name = f"DCMD_{self.rm_name_upper}_{cmd.name.value.upper()}"
        cmd_id = cmd.cmd_id.value
        
        if cmd.direction == "none":
            # __DION(cls, cmd)
            macro_def = (
                f"#define {macro_name} "
                f"__DION('{self.devctl_class}', {cmd_id})"
            )
        
        elif cmd.direction == "in":
            # __DIOT(cls, cmd, type_name) - pass type name, NOT sizeof()
            type_name = cmd.in_type.c_declaration
            macro_def = (
                f"#define {macro_name} "
                f"__DIOT('{self.devctl_class}', {cmd_id}, {type_name})"
            )
        
        elif cmd.direction == "out":
            # __DIOF(cls, cmd, type_name)
            type_name = cmd.out_type.c_declaration
            macro_def = (
                f"#define {macro_name} "
                f"__DIOF('{self.devctl_class}', {cmd_id}, {type_name})"
            )
        
        elif cmd.direction == "inout":
            # __DIOTF(cls, cmd, payload_struct_type)
            payload_type = self.generate_payload_struct_name(cmd)
            macro_def = (
                f"#define {macro_name} "
                f"__DIOTF('{self.devctl_class}', {cmd_id}, {payload_type})"
            )
        
        else:
            raise ValueError(f"Unknown direction: {cmd.direction}")
        
        return macro_name, macro_def
    
    def generate_payload_struct_name(self, cmd: DevCtlCommand) -> str:
        """
        Generate payload struct type name for inout command.
        
        Convention: <rm_name>_<cmd_name>_payload_t
        
        Args:
            cmd: DevCtlCommand entity (must be inout)
            
        Returns:
            Payload struct type name
        """
        return f"{self.rm_name}_{cmd.name.value}_payload_t"


class DevCtlPayload:
    """
    Value object representing an inout devctl payload structure.
    
    Payload is a union containing both input and output data.
    """
    
    def __init__(
        self,
        command_name: str,
        resource_manager_name: str,
        in_type: Optional[CType] = None,
        out_type: Optional[CType] = None,
    ) -> None:
        """
        Create payload definition.
        
        Args:
            command_name: Name of devctl command
            resource_manager_name: Name of resource manager
            in_type: Input payload type (optional)
            out_type: Output payload type (optional)
        """
        self.command_name = command_name
        self.resource_manager_name = resource_manager_name
        self.in_type = in_type
        self.out_type = out_type
    
    @property
    def type_name(self) -> str:
        """Payload struct type name."""
        return f"{self.resource_manager_name}_{self.command_name}_payload_t"
    
    def c_definition(self) -> str:
        """
        Generate C99 union definition for payload.
        
        Returns:
            Complete typedef union definition
        """
        lines = [
            f"typedef union {{",
        ]
        
        if self.in_type:
            lines.append(f"    {self.in_type.c_declaration} in;")
        
        if self.out_type:
            lines.append(f"    {self.out_type.c_declaration} out;")
        
        lines.append(f"}} {self.type_name};")
        
        return "\n".join(lines)
