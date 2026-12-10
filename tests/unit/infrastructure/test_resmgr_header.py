"""Tests for gen_resmgr.h generation."""

import pytest

from qnxidl.domain.resource_manager.entities import (
    DeviceStateDefinition,
    OCBDefinition,
    ResourceManager,
)
from qnxidl.domain.resource_manager.value_objects import (
    CIdentifier,
    Permission,
)
from qnxidl.infrastructure.templates.generators import ResmgrHeaderGenerator


@pytest.fixture
def rm_with_ocb_and_state():
    """Resource manager with OCB and device_state definitions."""
    rm = ResourceManager(
        name=CIdentifier("servo"),
        mount_path="/dev/servo",
        permissions=Permission("0666"),
        concurrency="single",
        devctls=[],
    )
    rm.set_ocb_definition(
        OCBDefinition(
            fields=[
                {"name": "client_id", "type": "uint32_t"},
                {"name": "nonblock", "type": "bool"},
            ]
        )
    )
    rm.set_device_state_definition(
        DeviceStateDefinition(
            fields=[
                {"name": "mode", "type": "uint32_t"},
                {"name": "enabled", "type": "bool"},
            ]
        )
    )
    return rm


class TestResmgrHeaderGenerator:
    """Tests for gen_resmgr.h generation."""

    def test_forward_declares_ocb_struct(self, rm_with_ocb_and_state):
        """Forward declares struct <name>_ocb_s."""
        gen = ResmgrHeaderGenerator(rm_with_ocb_and_state)
        header = gen.generate()

        assert "struct servo_ocb_s" in header
        assert "typedef" in header

    def test_forward_declares_attr_struct(self, rm_with_ocb_and_state):
        """Forward declares struct <name>_attr_s."""
        gen = ResmgrHeaderGenerator(rm_with_ocb_and_state)
        header = gen.generate()

        assert "struct servo_attr_s" in header

    def test_defines_iofunc_ocb_macro_before_include(self, rm_with_ocb_and_state):
        """Defines IOFUNC_OCB_T before #include <sys/iofunc.h>."""
        gen = ResmgrHeaderGenerator(rm_with_ocb_and_state)
        header = gen.generate()

        iofunc_macro_pos = header.find("#define IOFUNC_OCB_T")
        iofunc_include_pos = header.find("#include <sys/iofunc.h>")

        assert iofunc_macro_pos < iofunc_include_pos, (
            "IOFUNC_OCB_T macro must be defined before including iofunc.h"
        )

    def test_defines_iofunc_attr_macro_before_include(self, rm_with_ocb_and_state):
        """Defines IOFUNC_ATTR_T before #include <sys/iofunc.h>."""
        gen = ResmgrHeaderGenerator(rm_with_ocb_and_state)
        header = gen.generate()

        iofunc_macro_pos = header.find("#define IOFUNC_ATTR_T")
        iofunc_include_pos = header.find("#include <sys/iofunc.h>")

        assert iofunc_macro_pos < iofunc_include_pos

    def test_includes_required_headers(self, rm_with_ocb_and_state):
        """Includes necessary QNX headers."""
        gen = ResmgrHeaderGenerator(rm_with_ocb_and_state)
        header = gen.generate()

        assert "#include <sys/iofunc.h>" in header
        assert "#include <sys/dispatch.h>" in header

    def test_ocb_struct_contains_iofunc_ocb_header(self, rm_with_ocb_and_state):
        """OCB struct contains iofunc_ocb_t hdr field."""
        gen = ResmgrHeaderGenerator(rm_with_ocb_and_state)
        header = gen.generate()

        assert "iofunc_ocb_t hdr" in header

    def test_ocb_struct_contains_custom_fields(self, rm_with_ocb_and_state):
        """OCB struct contains user-defined fields."""
        gen = ResmgrHeaderGenerator(rm_with_ocb_and_state)
        header = gen.generate()

        assert "client_id" in header
        assert "nonblock" in header
        assert "uint32_t" in header
        assert "bool" in header

    def test_attr_struct_contains_iofunc_attr_header(self, rm_with_ocb_and_state):
        """Attr struct contains iofunc_attr_t hdr field."""
        gen = ResmgrHeaderGenerator(rm_with_ocb_and_state)
        header = gen.generate()

        assert "iofunc_attr_t hdr" in header

    def test_attr_struct_contains_device_state_fields(self, rm_with_ocb_and_state):
        """Attr struct contains device_state fields."""
        gen = ResmgrHeaderGenerator(rm_with_ocb_and_state)
        header = gen.generate()

        assert "mode" in header
        assert "enabled" in header

    def test_has_include_guard(self, rm_with_ocb_and_state):
        """Has proper include guards."""
        gen = ResmgrHeaderGenerator(rm_with_ocb_and_state)
        header = gen.generate()

        assert "#ifndef GEN_SERVO_RESMGR_H" in header
        assert "#define GEN_SERVO_RESMGR_H" in header
        assert "#endif" in header
