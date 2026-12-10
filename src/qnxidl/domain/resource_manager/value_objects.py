"""
Domain value objects for resource manager specifications.

Value objects are immutable, identified by their attributes (not by an ID).
They enforce domain invariants at construction time.
"""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

# C99 reserved keywords - comprehensive list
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

# Valid C99 primitive types
VALID_PRIMITIVE_TYPES = {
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
}

PRIMITIVE_TYPE_SIZES = {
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


@dataclass(frozen=True)
class CIdentifier:
    """
    Value object representing a valid C identifier.

    Invariants:
    - Matches C identifier syntax: [a-zA-Z_][a-zA-Z0-9_]*
    - Is not a reserved C keyword
    """

    value: str

    def __post_init__(self) -> None:
        """Validate identifier at construction time."""
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", self.value):
            raise ValueError(f"'{self.value}' is not a valid C identifier")

        if self.value in C_RESERVED_KEYWORDS:
            raise ValueError(f"'{self.value}' is a reserved C keyword")


@dataclass(frozen=True)
class Permission:
    """
    Value object representing file permission mode.

    Invariants:
    - Stored as valid octal string (e.g., "0644", "0755")
    - Converted to int internally
    - Must be in range 0000-0777
    """

    value: int  # Stored as integer
    _octal_string: str | None = None  # For debugging/display

    def __init__(self, octal_string: str) -> None:
        """
        Create permission from octal string.

        Args:
            octal_string: Octal permission string like "0644" or "0755"

        Raises:
            ValueError: If not valid octal or out of range
        """
        # Validate format: must be "0" followed by 1-4 octal digits
        if not re.match(r"^0[0-7]{1,4}$", octal_string):
            raise ValueError(
                f"Permission '{octal_string}' must be octal (e.g., '0644', '0755')"
            )

        # Convert to int
        int_value = int(octal_string, 8)

        # Validate range: should be <= 0o777
        if int_value > 0o777:
            raise ValueError(
                f"Permission {octal_string} out of valid octal range (0000-0777)"
            )

        # Use object.__setattr__ because frozen=True
        object.__setattr__(self, "value", int_value)
        object.__setattr__(self, "_octal_string", octal_string)


@dataclass(frozen=True)
class CommandID:
    """
    Value object representing a devctl command ID.

    Invariants:
    - Starts at 1 (not 0, to avoid confusion with unset)
    - Less than practical QNX limit (~256 for single byte in command encoding)
    """

    value: int

    def __post_init__(self) -> None:
        """Validate command ID at construction time."""
        if self.value < 1:
            raise ValueError(f"Command ID must be >= 1, got {self.value}")

        if self.value >= 10000:
            raise ValueError(
                f"Command ID {self.value} exceeds practical limit for QNX devctl"
            )


class CType(ABC):
    """
    Abstract base for C types (primitive or struct).

    Subclasses: PrimitiveType, StructType
    """

    @property
    @abstractmethod
    def c_declaration(self) -> str:
        """C declaration string (e.g., 'uint32_t', 'struct MyType')."""

    @property
    @abstractmethod
    def size_bytes(self) -> int:
        """Estimated size in bytes."""


@dataclass(frozen=True)
class PrimitiveType(CType):
    """
    Value object representing a C99 primitive type.

    Valid types: int8_t, uint8_t, int16_t, uint16_t,
                 int32_t, uint32_t, int64_t, uint64_t,
                 float, double, char, bool
    """

    name: str

    def __post_init__(self) -> None:
        """Validate primitive type at construction."""
        if self.name not in VALID_PRIMITIVE_TYPES:
            raise ValueError(
                f"'{self.name}' is not a valid primitive C99 type. "
                f"Valid types: {sorted(VALID_PRIMITIVE_TYPES)}"
            )

    @property
    def c_declaration(self) -> str:
        """C declaration is just the type name."""
        return self.name

    @property
    def size_bytes(self) -> int:
        """Size of primitive type in bytes."""
        return PRIMITIVE_TYPE_SIZES[self.name]


@dataclass(frozen=True)
class StructField:
    """Field within a struct."""

    name: str
    type: CType

    def __post_init__(self) -> None:
        """Validate field at construction."""
        try:
            CIdentifier(self.name)  # Validate name is valid identifier
        except ValueError as e:
            raise ValueError(f"Struct field: {e}") from e


class StructType(CType):
    """
    Value object representing a struct type.

    Invariants:
    - Name is valid C identifier
    - Has at least one field
    - Field names are unique and valid identifiers
    - Field types are valid primitives
    """

    def __init__(self, name: str, fields: list[dict]) -> None:
        """
        Create struct type.

        Args:
            name: Struct name (must be valid C identifier)
            fields: List of dicts with 'name' and 'type' keys

        Raises:
            ValueError: If invariants violated
        """
        # Validate name
        try:
            CIdentifier(name)
        except ValueError as e:
            raise ValueError(f"Struct name: {e}") from e

        # Validate has fields
        if not fields:
            raise ValueError("Struct must have at least one field")

        # Convert field dicts to StructField objects
        field_objects = []
        seen_names = set()

        for field_dict in fields:
            field_name = field_dict.get("name")
            field_type_name = field_dict.get("type")

            if not isinstance(field_name, str) or not isinstance(field_type_name, str):
                raise ValueError(
                    "Struct fields require string 'name' and 'type' values"
                )

            # Check for duplicate name
            if field_name in seen_names:
                raise ValueError(
                    f"Struct '{name}': duplicate field name '{field_name}'"
                )
            seen_names.add(field_name)

            # Validate name
            try:
                CIdentifier(field_name)
            except ValueError as e:
                raise ValueError(f"Struct '{name}' field: {e}") from e

            # Validate type
            if field_type_name not in VALID_PRIMITIVE_TYPES:
                raise ValueError(
                    f"Struct '{name}' field '{field_name}': "
                    f"type '{field_type_name}' is not a valid primitive C99 type"
                )

            field_type = PrimitiveType(field_type_name)
            field_objects.append(StructField(name=field_name, type=field_type))

        # Store attributes directly (not using dataclass)
        self.name = name
        self.fields = tuple(field_objects)
        self._is_initialized = True

    def __setattr__(self, name: str, value) -> None:
        """Make struct type immutable after initialization."""
        if hasattr(self, "_is_initialized"):
            raise AttributeError(f"cannot assign to field {name!r}")
        object.__setattr__(self, name, value)

    @property
    def c_declaration(self) -> str:
        """C declaration is 'struct <name>'."""
        return f"struct {self.name}"

    @property
    def size_bytes(self) -> int:
        """Estimate struct size from field sizes."""
        # Note: This is an estimate; real C alignment/padding varies
        return sum(field.type.size_bytes for field in self.fields)

    def __hash__(self) -> int:
        return hash((self.name, self.fields))

    def __eq__(self, other) -> bool:
        if not isinstance(other, StructType):
            return NotImplemented
        return self.name == other.name and self.fields == other.fields
