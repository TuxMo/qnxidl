"""
Tests for Resource Manager domain entities (aggregate roots).

Entities are mutable objects identified by an ID.
They coordinate value objects and enforce business logic/domain invariants.
"""

import pytest
from qnxidl.domain.resource_manager.entities import (
    DevCtlCommand,
    CustomType,
    OCBDefinition,
    DeviceStateDefinition,
    ResourceManager,
    ResourceManagerFactory,
)
from qnxidl.domain.resource_manager.value_objects import (
    CIdentifier, Permission, CommandID, PrimitiveType, StructType
)


class TestDevCtlCommand:
    """DevCtlCommand entity tests."""

    def test_valid_devctl_none_direction(self):
        """Create devctl with 'none' direction."""
        cmd = DevCtlCommand(
            name=CIdentifier("reset"),
            cmd_id=CommandID(1),
            direction="none"
        )
        assert cmd.name.value == "reset"
        assert cmd.cmd_id.value == 1
        assert cmd.direction == "none"
        assert cmd.in_type is None
        assert cmd.out_type is None

    def test_valid_devctl_in_direction(self):
        """Create devctl with 'in' direction and in_type."""
        in_type = PrimitiveType("uint32_t")
        cmd = DevCtlCommand(
            name=CIdentifier("setspeed"),
            cmd_id=CommandID(2),
            direction="in",
            in_type=in_type
        )
        assert cmd.direction == "in"
        assert cmd.in_type == in_type
        assert cmd.out_type is None

    def test_valid_devctl_out_direction(self):
        """Create devctl with 'out' direction and out_type."""
        out_type = PrimitiveType("int32_t")
        cmd = DevCtlCommand(
            name=CIdentifier("getstatus"),
            cmd_id=CommandID(3),
            direction="out",
            out_type=out_type
        )
        assert cmd.direction == "out"
        assert cmd.in_type is None
        assert cmd.out_type == out_type

    def test_valid_devctl_inout_direction(self):
        """Create devctl with 'inout' direction and both types."""
        in_type = PrimitiveType("uint32_t")
        out_type = PrimitiveType("int32_t")
        cmd = DevCtlCommand(
            name=CIdentifier("convert"),
            cmd_id=CommandID(4),
            direction="inout",
            in_type=in_type,
            out_type=out_type
        )
        assert cmd.direction == "inout"
        assert cmd.in_type == in_type
        assert cmd.out_type == out_type

    def test_invalid_direction_rejected(self):
        """Invalid direction is rejected."""
        with pytest.raises(ValueError, match="direction must be"):
            DevCtlCommand(
                name=CIdentifier("test"),
                cmd_id=CommandID(1),
                direction="invalid"
            )

    def test_direction_in_requires_in_type(self):
        """Direction 'in' requires in_type."""
        with pytest.raises(ValueError, match="'in' direction requires in_type"):
            DevCtlCommand(
                name=CIdentifier("test"),
                cmd_id=CommandID(1),
                direction="in"
            )

    def test_direction_out_requires_out_type(self):
        """Direction 'out' requires out_type."""
        with pytest.raises(ValueError, match="'out' direction requires out_type"):
            DevCtlCommand(
                name=CIdentifier("test"),
                cmd_id=CommandID(1),
                direction="out"
            )

    def test_direction_inout_requires_both_types(self):
        """Direction 'inout' requires both in_type and out_type."""
        with pytest.raises(ValueError, match="'inout' direction requires both"):
            DevCtlCommand(
                name=CIdentifier("test"),
                cmd_id=CommandID(1),
                direction="inout",
                in_type=PrimitiveType("uint32_t")
            )

    def test_direction_none_forbids_types(self):
        """Direction 'none' must not have types."""
        with pytest.raises(ValueError, match="'none' direction must not have"):
            DevCtlCommand(
                name=CIdentifier("test"),
                cmd_id=CommandID(1),
                direction="none",
                in_type=PrimitiveType("uint32_t")
            )

    def test_devctl_command_equality(self):
        """DevCtl commands are equal by ID, not identity."""
        cmd1 = DevCtlCommand(
            name=CIdentifier("reset"),
            cmd_id=CommandID(1),
            direction="none"
        )
        cmd2 = DevCtlCommand(
            name=CIdentifier("reset"),
            cmd_id=CommandID(1),
            direction="none"
        )
        assert cmd1 == cmd2
        assert cmd1.cmd_id == cmd2.cmd_id


class TestCustomType:
    """CustomType entity tests."""

    def test_valid_custom_type_creation(self):
        """Create custom type from struct."""
        struct = StructType("ServoConfig", [
            {"name": "angle", "type": "int32_t"},
            {"name": "speed", "type": "uint32_t"}
        ])
        custom = CustomType(type_def=struct)
        assert custom.type_def == struct
        assert custom.name == "ServoConfig"

    def test_custom_type_equality(self):
        """Custom types are equal by their type definition."""
        struct1 = StructType("Point", [{"name": "x", "type": "int32_t"}])
        struct2 = StructType("Point", [{"name": "x", "type": "int32_t"}])
        
        ct1 = CustomType(type_def=struct1)
        ct2 = CustomType(type_def=struct2)
        assert ct1 == ct2


class TestOCBDefinition:
    """OCBDefinition entity tests."""

    def test_valid_ocb_definition(self):
        """Create OCB definition with fields."""
        ocb = OCBDefinition(fields=[
            {"name": "client_id", "type": "uint32_t"},
            {"name": "is_nonblock", "type": "bool"}
        ])
        assert len(ocb.fields) == 2
        assert ocb.fields[0].name == "client_id"

    def test_ocb_cannot_be_empty(self):
        """OCB must have at least one field."""
        with pytest.raises(ValueError, match="at least one field"):
            OCBDefinition(fields=[])

    def test_ocb_field_names_must_be_unique(self):
        """OCB field names must be unique."""
        with pytest.raises(ValueError, match="duplicate"):
            OCBDefinition(fields=[
                {"name": "value", "type": "int32_t"},
                {"name": "value", "type": "uint32_t"}
            ])


class TestDeviceStateDefinition:
    """DeviceStateDefinition entity tests."""

    def test_valid_device_state_definition(self):
        """Create device_state definition."""
        dev_state = DeviceStateDefinition(fields=[
            {"name": "mode", "type": "uint32_t"},
            {"name": "enabled", "type": "bool"}
        ])
        assert len(dev_state.fields) == 2

    def test_device_state_cannot_be_empty(self):
        """device_state must have at least one field."""
        with pytest.raises(ValueError, match="at least one field"):
            DeviceStateDefinition(fields=[])


class TestResourceManager:
    """ResourceManager aggregate root entity tests."""

    def test_valid_resource_manager_creation(self):
        """Create a valid resource manager."""
        rm = ResourceManager(
            name=CIdentifier("vservo"),
            mount_path="/dev/vservo",
            permissions=Permission("0666"),
            concurrency="thread_pool",
            devctls=[
                DevCtlCommand(
                    name=CIdentifier("reset"),
                    cmd_id=CommandID(1),
                    direction="none"
                )
            ]
        )
        assert rm.name.value == "vservo"
        assert rm.mount_path == "/dev/vservo"
        assert len(rm.devctls) == 1

    def test_resource_manager_name_must_be_valid_identifier(self):
        """Resource manager name must be valid C identifier."""
        with pytest.raises(ValueError):
            ResourceManager(
                name=CIdentifier("123invalid"),
                mount_path="/dev/test",
                permissions=Permission("0666"),
                concurrency="single",
                devctls=[]
            )

    def test_resource_manager_mount_path_must_be_valid(self):
        """Mount path must be non-empty."""
        with pytest.raises(ValueError, match="mount_path"):
            ResourceManager(
                name=CIdentifier("test"),
                mount_path="",
                permissions=Permission("0666"),
                concurrency="single",
                devctls=[]
            )

    def test_resource_manager_concurrency_must_be_valid(self):
        """Concurrency must be 'single' or 'thread_pool'."""
        with pytest.raises(ValueError, match="concurrency"):
            ResourceManager(
                name=CIdentifier("test"),
                mount_path="/dev/test",
                permissions=Permission("0666"),
                concurrency="invalid",
                devctls=[]
            )

    def test_resource_manager_devctl_command_ids_must_be_unique(self):
        """DevCtl command IDs must be unique."""
        with pytest.raises(ValueError, match="duplicate command ID"):
            ResourceManager(
                name=CIdentifier("test"),
                mount_path="/dev/test",
                permissions=Permission("0666"),
                concurrency="single",
                devctls=[
                    DevCtlCommand(
                        name=CIdentifier("cmd1"),
                        cmd_id=CommandID(1),
                        direction="none"
                    ),
                    DevCtlCommand(
                        name=CIdentifier("cmd2"),
                        cmd_id=CommandID(1),  # duplicate ID
                        direction="none"
                    )
                ]
            )

    def test_resource_manager_devctl_command_names_must_be_unique(self):
        """DevCtl command names must be unique."""
        with pytest.raises(ValueError, match="duplicate command name"):
            ResourceManager(
                name=CIdentifier("test"),
                mount_path="/dev/test",
                permissions=Permission("0666"),
                concurrency="single",
                devctls=[
                    DevCtlCommand(
                        name=CIdentifier("reset"),
                        cmd_id=CommandID(1),
                        direction="none"
                    ),
                    DevCtlCommand(
                        name=CIdentifier("reset"),  # duplicate name
                        cmd_id=CommandID(2),
                        direction="none"
                    )
                ]
            )

    def test_resource_manager_add_devctl_command(self):
        """Add devctl command to resource manager."""
        rm = ResourceManager(
            name=CIdentifier("test"),
            mount_path="/dev/test",
            permissions=Permission("0666"),
            concurrency="single",
            devctls=[]
        )
        
        cmd = DevCtlCommand(
            name=CIdentifier("newcmd"),
            cmd_id=CommandID(1),
            direction="none"
        )
        
        rm.add_devctl_command(cmd)
        assert len(rm.devctls) == 1
        assert rm.devctls[0] == cmd

    def test_cannot_add_duplicate_command_id(self):
        """Cannot add command with duplicate ID."""
        rm = ResourceManager(
            name=CIdentifier("test"),
            mount_path="/dev/test",
            permissions=Permission("0666"),
            concurrency="single",
            devctls=[
                DevCtlCommand(
                    name=CIdentifier("cmd1"),
                    cmd_id=CommandID(1),
                    direction="none"
                )
            ]
        )
        
        with pytest.raises(ValueError, match="duplicate command ID"):
            rm.add_devctl_command(
                DevCtlCommand(
                    name=CIdentifier("cmd2"),
                    cmd_id=CommandID(1),
                    direction="none"
                )
            )

    def test_resource_manager_add_custom_type(self):
        """Add custom type to resource manager."""
        rm = ResourceManager(
            name=CIdentifier("test"),
            mount_path="/dev/test",
            permissions=Permission("0666"),
            concurrency="single",
            devctls=[]
        )
        
        struct = StructType("MyType", [{"name": "x", "type": "int32_t"}])
        custom = CustomType(type_def=struct)
        
        rm.add_custom_type(custom)
        assert len(rm.custom_types) == 1
        assert rm.custom_types[0] == custom

    def test_resource_manager_add_ocb_definition(self):
        """Add OCB definition to resource manager."""
        rm = ResourceManager(
            name=CIdentifier("test"),
            mount_path="/dev/test",
            permissions=Permission("0666"),
            concurrency="single",
            devctls=[]
        )
        
        ocb = OCBDefinition(fields=[{"name": "id", "type": "uint32_t"}])
        rm.set_ocb_definition(ocb)
        
        assert rm.ocb is not None
        assert len(rm.ocb.fields) == 1


class TestResourceManagerFactory:
    """ResourceManagerFactory service tests."""

    def test_factory_creates_valid_resource_manager(self):
        """Factory creates resource manager from spec dict."""
        spec = {
            "name": "kvstore",
            "mount_path": "/dev/kvstore",
            "permissions": "0666",
            "runtime": {"concurrency": "single"},
            "devctls": [
                {
                    "name": "get",
                    "cmd_id": 1,
                    "direction": "in",
                    "in_type": "uint32_t"
                }
            ]
        }
        
        rm = ResourceManagerFactory.from_spec(spec)
        assert rm.name.value == "kvstore"
        assert rm.mount_path == "/dev/kvstore"
        assert len(rm.devctls) == 1

    def test_factory_validates_spec_before_creation(self):
        """Factory validates spec and raises on invalid input."""
        invalid_spec = {
            "name": "123invalid",  # invalid identifier
            "mount_path": "/dev/test",
            "permissions": "0666",
            "runtime": {"concurrency": "single"},
            "devctls": []
        }
        
        with pytest.raises(ValueError):
            ResourceManagerFactory.from_spec(invalid_spec)
