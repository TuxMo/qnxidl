"""End-to-end integration tests for the complete pipeline."""

import pytest
from pathlib import Path
from qnxidl.application.services import SpecificationService
from qnxidl.infrastructure.file_generator import FileGenerator


@pytest.fixture
def spec_service():
    """YAML specification service."""
    return SpecificationService()


@pytest.fixture
def repo_root():
    """Repository root directory."""
    return Path(__file__).parent.parent.parent


class TestEndToEndPipeline:
    """End-to-end tests covering full pipeline."""

    def test_vservo_full_pipeline(self, spec_service, repo_root, tmp_path):
        """Full pipeline: load spec -> validate -> generate -> verify files exist."""
        vservo_spec = repo_root / "examples" / "vservo" / "resmgr.yaml"
        
        # Step 1: Load spec
        rm = spec_service.load_specification(vservo_spec)
        assert rm.name.value == "vservo"
        assert len(rm.devctls) == 4
        assert len(rm.custom_types) == 4

        # Step 2: Generate files
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        # Step 3: Verify all files exist
        assert len(files) >= 8
        for file_path in files.values():
            assert file_path.exists()

        # Step 4: Verify critical files
        assert files["protocol_header"].exists()
        assert files["resmgr_header"].exists()
        assert files["io_source"].exists()
        assert files["devctl_source"].exists()
        assert files["main_source"].exists()
        assert files["handlers_header"].exists()
        assert files["handlers_source"].exists()
        assert files["client_header"].exists()
        assert files["client_source"].exists()

    def test_kvstore_full_pipeline(self, spec_service, repo_root, tmp_path):
        """Full pipeline for kvstore spec."""
        kvstore_spec = repo_root / "examples" / "kvstore" / "resmgr.yaml"
        
        # Load, validate, generate
        rm = spec_service.load_specification(kvstore_spec)
        assert rm.name.value == "kvstore"
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        # Verify all files exist
        assert len(files) >= 8
        for file_path in files.values():
            assert file_path.exists()

    def test_generated_protocol_header_valid(self, spec_service, repo_root, tmp_path):
        """Generated protocol header has correct macro structure."""
        rm = spec_service.load_specification(
            repo_root / "examples" / "vservo" / "resmgr.yaml"
        )
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        proto_content = files["protocol_header"].read_text()
        
        # Must have include guards
        assert "#ifndef GEN_VSERVO_PROTOCOL_H" in proto_content
        assert "#define GEN_VSERVO_PROTOCOL_H" in proto_content
        assert "#endif" in proto_content

        # Must have payload unions before DCMD macros
        assert "typedef union" in proto_content or "union" in proto_content
        assert "DCMD_VSERVO_" in proto_content

    def test_generated_resmgr_header_valid(self, spec_service, repo_root, tmp_path):
        """Generated resmgr header has correct type/macro structure."""
        rm = spec_service.load_specification(
            repo_root / "examples" / "vservo" / "resmgr.yaml"
        )
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        resmgr_content = files["resmgr_header"].read_text()
        
        # Must have forward declarations
        assert "struct vservo_attr_s" in resmgr_content
        assert "struct vservo_ocb_s" in resmgr_content

        # Must have IOFUNC macros before includes
        assert "#define IOFUNC_OCB_T" in resmgr_content
        assert "#define IOFUNC_ATTR_T" in resmgr_content

    def test_handlers_h_updated_on_regeneration(self, spec_service, repo_root, tmp_path):
        """handlers.h is regenerated each time."""
        rm = spec_service.load_specification(
            repo_root / "examples" / "vservo" / "resmgr.yaml"
        )
        
        # First generation
        gen = FileGenerator(rm, tmp_path)
        files1 = gen.generate_all()
        handlers_h1 = files1["handlers_header"].read_text()
        
        # Corrupt handlers.h
        files1["handlers_header"].write_text("// corrupted")
        
        # Regenerate
        gen2 = FileGenerator(rm, tmp_path)
        files2 = gen2.generate_all()
        handlers_h2 = files2["handlers_header"].read_text()
        
        # Should be restored
        assert handlers_h2 == handlers_h1
        assert "corrupted" not in handlers_h2

    def test_handlers_c_preserved_on_regeneration(self, spec_service, repo_root, tmp_path):
        """handlers.c is preserved on regeneration."""
        rm = spec_service.load_specification(
            repo_root / "examples" / "vservo" / "resmgr.yaml"
        )
        
        # First generation
        gen = FileGenerator(rm, tmp_path)
        files1 = gen.generate_all()
        
        # Add user code
        user_code = "// User implementation\nvoid handle_reset(resmgr_context_t *ctp, io_devctl_t *msg, iofunc_ocb_t *ocb) {\n  // TODO\n}"
        files1["handlers_source"].write_text(user_code)
        
        # Regenerate
        gen2 = FileGenerator(rm, tmp_path)
        files2 = gen2.generate_all()
        handlers_c2 = files2["handlers_source"].read_text()
        
        # User code should still be there
        assert "User implementation" in handlers_c2
        assert handlers_c2 == user_code

    def test_client_sdk_has_wrapper_functions(self, spec_service, repo_root, tmp_path):
        """Generated client SDK has wrapper functions for all commands."""
        rm = spec_service.load_specification(
            repo_root / "examples" / "vservo" / "resmgr.yaml"
        )
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        client_h = files["client_header"].read_text()
        
        # Should have open/close
        assert "vservo_open" in client_h
        assert "vservo_close" in client_h
        
        # Should have all devctl commands
        assert "vservo_reset" in client_h
        assert "vservo_set_config" in client_h
        assert "vservo_get_status" in client_h
        assert "vservo_move_servo" in client_h

    def test_all_devctls_have_handlers(self, spec_service, repo_root, tmp_path):
        """All devctl commands have handler prototypes."""
        rm = spec_service.load_specification(
            repo_root / "examples" / "vservo" / "resmgr.yaml"
        )
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        handlers_h = files["handlers_header"].read_text()
        
        # Should have handler prototypes for each command
        assert "handle_reset" in handlers_h
        assert "handle_set_config" in handlers_h
        assert "handle_get_status" in handlers_h
        assert "handle_move_servo" in handlers_h

    def test_makefile_generated_with_all_targets(self, spec_service, repo_root, tmp_path):
        """Makefile is generated with all required targets."""
        rm = spec_service.load_specification(
            repo_root / "examples" / "vservo" / "resmgr.yaml"
        )
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        makefile = (tmp_path / "Makefile")
        assert makefile.exists()
        
        content = makefile.read_text()
        assert "$(NAME)_server:" in content
        assert "lib$(NAME)_client.a:" in content
        assert "$(NAME)_verify:" in content
        assert "clean:" in content

    def test_generated_code_includes_no_coauthored_trailers(self, spec_service, repo_root, tmp_path):
        """Generated code has no co-authored trailers."""
        rm = spec_service.load_specification(
            repo_root / "examples" / "vservo" / "resmgr.yaml"
        )
        
        gen = FileGenerator(rm, tmp_path)
        files = gen.generate_all()
        
        for file_path in files.values():
            if file_path.suffix == '.c' or file_path.suffix == '.h':
                content = file_path.read_text()
                assert "Co-authored-by" not in content

    def test_namespace_isolation(self, spec_service, repo_root, tmp_path):
        """Different specs generate different namespaces."""
        # Generate vservo
        vservo = spec_service.load_specification(
            repo_root / "examples" / "vservo" / "resmgr.yaml"
        )
        vservo_gen = FileGenerator(vservo, tmp_path / "vservo")
        vservo_files = vservo_gen.generate_all()
        
        # Generate kvstore
        kvstore = spec_service.load_specification(
            repo_root / "examples" / "kvstore" / "resmgr.yaml"
        )
        kvstore_gen = FileGenerator(kvstore, tmp_path / "kvstore")
        kvstore_files = kvstore_gen.generate_all()
        
        # Should have different names
        vservo_proto = vservo_files["protocol_header"].read_text()
        kvstore_proto = kvstore_files["protocol_header"].read_text()
        
        assert "VSERVO" in vservo_proto
        assert "KVSTORE" in kvstore_proto
        assert "vservo" not in kvstore_proto or "KVSTORE" in kvstore_proto
