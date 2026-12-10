"""
Tests for Resource Manager domain value objects.

Value objects are immutable, identified by their attributes (not ID).
They enforce domain invariants at construction time.
"""

import pytest

from qnxidl.domain.resource_manager.value_objects import (
    CIdentifier,
    CommandID,
    CType,
    Permission,
    PrimitiveType,
    StructType,
)


class TestCIdentifier:
    """CIdentifier value object tests."""

    def test_valid_c_identifier_accepted(self):
        """Valid C identifiers are accepted."""
        assert CIdentifier("simple").value == "simple"
        assert CIdentifier("_private").value == "_private"
        assert CIdentifier("MyStruct_v2").value == "MyStruct_v2"
        assert CIdentifier("CONSTANT_123").value == "CONSTANT_123"

    def test_invalid_identifier_rejected(self):
        """Invalid identifiers raise ValueError."""
        with pytest.raises(ValueError, match="not a valid C identifier"):
            CIdentifier("123invalid")  # starts with digit

        with pytest.raises(ValueError, match="not a valid C identifier"):
            CIdentifier("my-var")  # contains hyphen

        with pytest.raises(ValueError, match="not a valid C identifier"):
            CIdentifier("my var")  # contains space

        with pytest.raises(ValueError, match="not a valid C identifier"):
            CIdentifier("")  # empty

    def test_reserved_keyword_rejected(self):
        """C reserved keywords are rejected."""
        reserved = ["int", "void", "struct", "if", "while", "auto", "return"]
        for keyword in reserved:
            with pytest.raises(ValueError, match="reserved C keyword"):
                CIdentifier(keyword)

    def test_identifier_equality(self):
        """Value objects are equal by value, not identity."""
        id1 = CIdentifier("myvar")
        id2 = CIdentifier("myvar")
        assert id1 == id2
        assert hash(id1) == hash(id2)

    def test_identifier_immutable(self):
        """Value objects are immutable."""
        identifier = CIdentifier("test")
        with pytest.raises(AttributeError):
            identifier.value = "changed"


class TestPermission:
    """Permission value object tests."""

    def test_valid_octal_permission(self):
        """Valid octal permissions are accepted."""
        assert Permission("0644").value == 0o644
        assert Permission("0755").value == 0o755
        assert Permission("0666").value == 0o666
        assert Permission("0400").value == 0o400

    def test_invalid_octal_permission_rejected(self):
        """Invalid octal strings are rejected."""
        with pytest.raises(ValueError, match="must be octal"):
            Permission("0888")  # 8 is invalid in octal

        with pytest.raises(ValueError, match="must be octal"):
            Permission("644")  # missing leading 0

        with pytest.raises(ValueError, match="must be octal"):
            Permission("0644a")  # non-numeric suffix

        with pytest.raises(ValueError, match="must be octal"):
            Permission("")  # empty

    def test_permission_range_validation(self):
        """Permissions must be in valid range (0000-0777)."""
        with pytest.raises(ValueError, match="out of valid octal range"):
            Permission("01777")  # too large in octal

    def test_permission_equality(self):
        """Permissions are equal by value."""
        p1 = Permission("0666")
        p2 = Permission("0666")
        assert p1 == p2
        assert p1.value == p2.value

    def test_permission_immutable(self):
        """Permissions are immutable."""
        perm = Permission("0644")
        with pytest.raises(AttributeError):
            perm.value = 0o755


class TestCommandID:
    """CommandID value object tests."""

    def test_valid_command_id(self):
        """Valid command IDs are accepted."""
        # QNX user command IDs start at 1 to avoid confusion with 0 (unset)
        assert CommandID(1).value == 1
        assert CommandID(100).value == 100
        assert CommandID(255).value == 255

    def test_command_id_starts_at_one(self):
        """Command IDs must start at 1 (not 0)."""
        with pytest.raises(ValueError, match="must be >= 1"):
            CommandID(0)

    def test_command_id_negative_rejected(self):
        """Negative command IDs are rejected."""
        with pytest.raises(ValueError, match="must be >= 1"):
            CommandID(-1)

    def test_command_id_reasonable_upper_bound(self):
        """Very large command IDs are rejected (QNX practical limit)."""
        # QNX devctl commands use a portion of the int for cmd bits
        with pytest.raises(ValueError, match="exceeds practical limit"):
            CommandID(10000)

    def test_command_id_equality(self):
        """Command IDs are equal by value."""
        c1 = CommandID(42)
        c2 = CommandID(42)
        assert c1 == c2
        assert c1.value == c2.value

    def test_command_id_immutable(self):
        """Command IDs are immutable."""
        cmd_id = CommandID(42)
        with pytest.raises(AttributeError):
            cmd_id.value = 43


class TestPrimitiveType:
    """PrimitiveType value object tests."""

    def test_valid_primitive_types(self):
        """All valid C99 primitive types are accepted."""
        valid_types = [
            "int8_t",
            "uint8_t",
            "int16_t",
            "uint16_t",
            "int32_t",
            "uint32_t",
            "int64_t",
            "uint64_t",
            "float",
            "double",
            "char",
            "bool",
        ]
        for type_name in valid_types:
            prim = PrimitiveType(type_name)
            assert prim.name == type_name
            assert prim.c_declaration == type_name

    def test_invalid_primitive_type_rejected(self):
        """Invalid or non-primitive types are rejected."""
        invalid_types = ["string", "void", "FILE", "my_struct", "int*"]
        for type_name in invalid_types:
            with pytest.raises(ValueError, match="not a valid primitive C99 type"):
                PrimitiveType(type_name)

    def test_primitive_type_size_estimate(self):
        """Primitive types return accurate size estimates."""
        size_map = {
            "int8_t": 1,
            "uint8_t": 1,
            "char": 1,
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
        for type_name, expected_size in size_map.items():
            prim = PrimitiveType(type_name)
            assert prim.size_bytes == expected_size

    def test_primitive_type_equality(self):
        """Primitive types are equal by name."""
        t1 = PrimitiveType("int32_t")
        t2 = PrimitiveType("int32_t")
        assert t1 == t2

    def test_primitive_type_immutable(self):
        """Primitive types are immutable."""
        prim = PrimitiveType("int32_t")
        with pytest.raises(AttributeError):
            prim.name = "uint32_t"


class TestStructType:
    """StructType value object tests."""

    def test_valid_struct_type_creation(self):
        """Valid struct types are created from name and fields."""
        fields = [
            {"name": "count", "type": "uint32_t"},
            {"name": "enabled", "type": "bool"},
        ]
        struct = StructType("ServoConfig", fields)

        assert struct.name == "ServoConfig"
        assert len(struct.fields) == 2
        assert struct.fields[0].name == "count"
        assert struct.fields[0].type.name == "uint32_t"

    def test_struct_name_must_be_valid_identifier(self):
        """Struct names must be valid C identifiers."""
        with pytest.raises(ValueError):
            StructType("123invalid", [])

    def test_struct_cannot_be_empty(self):
        """Structs must have at least one field."""
        with pytest.raises(ValueError, match="must have at least one field"):
            StructType("Empty", [])

    def test_struct_field_names_must_be_unique(self):
        """Struct field names must be unique."""
        fields = [
            {"name": "value", "type": "int32_t"},
            {"name": "value", "type": "uint32_t"},  # duplicate
        ]
        with pytest.raises(ValueError, match="duplicate field name"):
            StructType("BadStruct", fields)

    def test_struct_field_names_must_be_valid_identifiers(self):
        """Struct field names must be valid C identifiers."""
        fields = [
            {"name": "123invalid", "type": "int32_t"},
        ]
        with pytest.raises(ValueError, match="not a valid C identifier"):
            StructType("BadStruct", fields)

    def test_struct_field_types_must_be_valid(self):
        """Struct field types must be valid primitives."""
        fields = [
            {"name": "value", "type": "not_a_type"},
        ]
        with pytest.raises(ValueError, match="not a valid primitive"):
            StructType("BadStruct", fields)

    def test_struct_size_estimation(self):
        """Struct size is estimated from field sizes."""
        fields = [
            {"name": "a", "type": "uint32_t"},  # 4 bytes
            {"name": "b", "type": "bool"},  # 1 byte
        ]
        struct = StructType("Simple", fields)
        # Note: actual size with padding may differ, this is an estimate
        assert struct.size_bytes >= 5

    def test_struct_type_equality(self):
        """Struct types are equal by name and fields."""
        fields1 = [{"name": "x", "type": "int32_t"}]
        fields2 = [{"name": "x", "type": "int32_t"}]

        s1 = StructType("Point", fields1)
        s2 = StructType("Point", fields2)
        assert s1 == s2

    def test_struct_type_immutable(self):
        """Struct types are immutable after creation."""
        fields = [{"name": "x", "type": "int32_t"}]
        struct = StructType("Point", fields)
        with pytest.raises(AttributeError):
            struct.name = "Changed"


class TestCType:
    """CType abstract base tests (via subclasses)."""

    def test_primitive_is_ctype(self):
        """PrimitiveType is a CType."""
        prim = PrimitiveType("int32_t")
        assert isinstance(prim, CType)

    def test_struct_is_ctype(self):
        """StructType is a CType."""
        struct = StructType("Simple", [{"name": "x", "type": "int32_t"}])
        assert isinstance(struct, CType)
