"""
Domain entities (aggregate roots) for resource manager specifications.

Entities are mutable objects identified by an ID.
They coordinate value objects and enforce business logic/domain invariants.
"""

from typing import List, Optional
from qnxidl.domain.resource_manager.value_objects import (
    CIdentifier, Permission, CommandID, CType, PrimitiveType, StructType
)


class DevCtlCommand:
    """
    Entity representing a device control command.
    
    Identified by its command ID.
    Invariants:
    - Direction must be one of: none, in, out, inout
    - For 'in' or 'inout', in_type must be provided
    - For 'out' or 'inout', out_type must be provided
    - For 'none', neither in_type nor out_type should be provided
    """
    
    VALID_DIRECTIONS = {"none", "in", "out", "inout"}
    
    def __init__(
        self,
        name: CIdentifier,
        cmd_id: CommandID,
        direction: str,
        in_type: Optional[CType] = None,
        out_type: Optional[CType] = None,
    ) -> None:
        """
        Create devctl command.
        
        Args:
            name: Command name
            cmd_id: Unique command ID
            direction: 'none', 'in', 'out', or 'inout'
            in_type: Type for input (if direction is 'in' or 'inout')
            out_type: Type for output (if direction is 'out' or 'inout')
            
        Raises:
            ValueError: If invariants violated
        """
        if direction not in self.VALID_DIRECTIONS:
            raise ValueError(
                f"direction must be one of {self.VALID_DIRECTIONS}, got {direction!r}"
            )
        
        # Validate type requirements per direction
        if direction == "in" and in_type is None:
            raise ValueError("'in' direction requires in_type")
        
        if direction == "out" and out_type is None:
            raise ValueError("'out' direction requires out_type")
        
        if direction == "inout" and (in_type is None or out_type is None):
            raise ValueError("'inout' direction requires both in_type and out_type")
        
        if direction == "none" and (in_type is not None or out_type is not None):
            raise ValueError("'none' direction must not have in_type or out_type")
        
        self.name = name
        self.cmd_id = cmd_id
        self.direction = direction
        self.in_type = in_type
        self.out_type = out_type
    
    def __eq__(self, other) -> bool:
        """Entities are equal by their ID."""
        if not isinstance(other, DevCtlCommand):
            return NotImplemented
        return self.cmd_id == other.cmd_id
    
    def __hash__(self) -> int:
        return hash(self.cmd_id)


class CustomType:
    """
    Entity representing a custom type definition.
    
    Wraps a StructType value object.
    Identified by the struct name.
    """
    
    def __init__(self, type_def: StructType) -> None:
        """
        Create custom type.
        
        Args:
            type_def: Struct type definition
        """
        self.type_def = type_def
    
    @property
    def name(self) -> str:
        """Name of the custom type."""
        return self.type_def.name
    
    def __eq__(self, other) -> bool:
        """Custom types are equal by their type definition."""
        if not isinstance(other, CustomType):
            return NotImplemented
        return self.type_def == other.type_def
    
    def __hash__(self) -> int:
        return hash(self.type_def)


class OCBDefinition:
    """
    Entity representing per-open context block (OCB) field definitions.
    
    Invariants:
    - Must have at least one field
    - Field names must be unique
    - Field types must be valid primitives
    """
    
    def __init__(self, fields: List[dict]) -> None:
        """
        Create OCB definition.
        
        Args:
            fields: List of field dicts with 'name' and 'type'
            
        Raises:
            ValueError: If invariants violated
        """
        # Use StructType-like validation (but allow empty for now, will check below)
        if not fields:
            raise ValueError("OCB must have at least one field")
        
        # Create a temporary struct-like object for validation
        struct = StructType("_OCB", fields)
        self.fields = struct.fields


class DeviceStateDefinition:
    """
    Entity representing device_state field definitions.
    
    Invariants:
    - Must have at least one field
    - Field names must be unique
    - Field types must be valid primitives
    """
    
    def __init__(self, fields: List[dict]) -> None:
        """
        Create device_state definition.
        
        Args:
            fields: List of field dicts with 'name' and 'type'
            
        Raises:
            ValueError: If invariants violated
        """
        if not fields:
            raise ValueError("device_state must have at least one field")
        
        # Create a temporary struct-like object for validation
        struct = StructType("_DeviceState", fields)
        self.fields = struct.fields


class ResourceManager:
    """
    Aggregate root representing a complete resource manager specification.
    
    Invariants:
    - Name is valid C identifier
    - mount_path is non-empty
    - permissions are valid octal
    - concurrency is 'single' or 'thread_pool'
    - devctl command IDs are unique
    - devctl command names are unique
    """
    
    VALID_CONCURRENCY = {"single", "thread_pool"}
    
    def __init__(
        self,
        name: CIdentifier,
        mount_path: str,
        permissions: Permission,
        concurrency: str,
        devctls: List[DevCtlCommand],
        custom_types: Optional[List[CustomType]] = None,
        ocb: Optional[OCBDefinition] = None,
        device_state: Optional[DeviceStateDefinition] = None,
    ) -> None:
        """
        Create resource manager.
        
        Args:
            name: Resource manager name
            mount_path: Device mount path (e.g., '/dev/vservo')
            permissions: File permissions (octal)
            concurrency: 'single' or 'thread_pool'
            devctls: List of devctl commands
            custom_types: Optional custom type definitions
            ocb: Optional per-open context block definition
            device_state: Optional device state definition
            
        Raises:
            ValueError: If invariants violated
        """
        if not mount_path:
            raise ValueError("mount_path must be non-empty")
        
        if concurrency not in self.VALID_CONCURRENCY:
            raise ValueError(
                f"concurrency must be one of {self.VALID_CONCURRENCY}, got {concurrency!r}"
            )
        
        # Validate devctl command IDs and names are unique
        cmd_ids = set()
        cmd_names = set()
        
        for cmd in devctls:
            if cmd.cmd_id in cmd_ids:
                raise ValueError(f"duplicate command ID: {cmd.cmd_id.value}")
            cmd_ids.add(cmd.cmd_id)
            
            if cmd.name.value in cmd_names:
                raise ValueError(f"duplicate command name: {cmd.name.value}")
            cmd_names.add(cmd.name.value)
        
        self.name = name
        self.mount_path = mount_path
        self.permissions = permissions
        self.concurrency = concurrency
        self.devctls = devctls
        self.custom_types = custom_types or []
        self.ocb = ocb
        self.device_state = device_state
    
    def add_devctl_command(self, cmd: DevCtlCommand) -> None:
        """
        Add a devctl command to this resource manager.
        
        Args:
            cmd: DevCtlCommand to add
            
        Raises:
            ValueError: If command ID or name already exists
        """
        # Check for duplicate ID
        for existing in self.devctls:
            if existing.cmd_id == cmd.cmd_id:
                raise ValueError(f"duplicate command ID: {cmd.cmd_id.value}")
            if existing.name.value == cmd.name.value:
                raise ValueError(f"duplicate command name: {cmd.name.value}")
        
        self.devctls.append(cmd)
    
    def add_custom_type(self, custom_type: CustomType) -> None:
        """
        Add a custom type definition.
        
        Args:
            custom_type: CustomType to add
        """
        self.custom_types.append(custom_type)
    
    def set_ocb_definition(self, ocb: OCBDefinition) -> None:
        """
        Set the per-open context block definition.
        
        Args:
            ocb: OCBDefinition to set
        """
        self.ocb = ocb
    
    def set_device_state_definition(self, device_state: DeviceStateDefinition) -> None:
        """
        Set the device_state definition.
        
        Args:
            device_state: DeviceStateDefinition to set
        """
        self.device_state = device_state


class ResourceManagerFactory:
    """
    Factory service for creating ResourceManager from YAML spec dictionaries.
    
    Uses domain value objects and entities to enforce invariants.
    """
    
    @staticmethod
    def from_spec(spec_dict: dict) -> ResourceManager:
        """
        Create a ResourceManager from a specification dictionary.
        
        Args:
            spec_dict: Dictionary from resmgr.yaml
            
        Returns:
            Validated ResourceManager entity
            
        Raises:
            ValueError: If spec is invalid
            KeyError: If required fields are missing
        """
        # Extract and validate basic fields
        name = CIdentifier(spec_dict["name"])
        mount_path = spec_dict.get("mount_path", f"/dev/{spec_dict['name']}")
        permissions = Permission(spec_dict.get("permissions", "0666"))
        
        runtime_config = spec_dict.get("runtime", {})
        concurrency = runtime_config.get("concurrency", "thread_pool")
        
        # Build custom types FIRST (before devctls reference them)
        custom_types = []
        custom_types_map = {}  # Map type name -> StructType
        for type_name, type_spec in spec_dict.get("types", {}).items():
            struct = StructType(type_name, type_spec.get("fields", []))
            custom = CustomType(type_def=struct)
            custom_types.append(custom)
            custom_types_map[type_name] = struct

        # Helper to resolve type (primitive or custom)
        def resolve_type(type_name: str) -> CType:
            # Check if it's a custom type
            if type_name in custom_types_map:
                return custom_types_map[type_name]
            # Otherwise assume it's a primitive type
            return PrimitiveType(type_name)
        
        # Build devctl commands (now custom types are available)
        devctls = []
        for devctl_spec in spec_dict.get("devctls", []):
            cmd_name = CIdentifier(devctl_spec["name"])
            cmd_id = CommandID(devctl_spec.get("cmd_id", len(devctls) + 1))
            direction = devctl_spec.get("direction", "none")
            
            # Build in/out types (can be primitive or custom)
            in_type = None
            if "in_type" in devctl_spec:
                in_type = resolve_type(devctl_spec["in_type"])
            
            out_type = None
            if "out_type" in devctl_spec:
                out_type = resolve_type(devctl_spec["out_type"])
            
            cmd = DevCtlCommand(
                name=cmd_name,
                cmd_id=cmd_id,
                direction=direction,
                in_type=in_type,
                out_type=out_type
            )
            devctls.append(cmd)
        
        # Build OCB if defined
        ocb = None
        if "ocb" in spec_dict:
            ocb = OCBDefinition(fields=spec_dict["ocb"].get("fields", []))
        
        # Build device_state if defined
        device_state = None
        if "device_state" in spec_dict:
            device_state = DeviceStateDefinition(
                fields=spec_dict["device_state"].get("fields", [])
            )
        
        # Create resource manager
        return ResourceManager(
            name=name,
            mount_path=mount_path,
            permissions=permissions,
            concurrency=concurrency,
            devctls=devctls,
            custom_types=custom_types,
            ocb=ocb,
            device_state=device_state
        )
