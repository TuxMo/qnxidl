"""Build System & QEMU Automation"""
import pytest
import tempfile
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from qnxidl.build_system import BuildConfig, QEMUConfig, BuildCommand, VerifyCommand


class TestBuildConfig:
    """Test build configuration"""

    def test_build_config_initialization(self):
        config = BuildConfig(
            source_dir="/tmp/src",
            build_dir="/tmp/build",
            target_arch="aarch64",
        )
        assert config.source_dir == "/tmp/src"
        assert config.build_dir == "/tmp/build"
        assert config.target_arch == "aarch64"

    def test_build_config_defaults(self):
        config = BuildConfig(source_dir="/tmp/src")
        assert config.build_dir == "/tmp/build"  # default
        assert config.target_arch == "x86_64"  # default
        assert config.optimization == "O2"  # default
        assert config.debug_symbols is True  # default

    def test_build_config_compiler_flags(self):
        config = BuildConfig(
            source_dir="/tmp/src",
            compiler="qcc",
            cflags="-Wall -Wextra"
        )
        assert config.compiler == "qcc"
        assert "-Wall" in config.cflags

    def test_build_config_qnx_specific(self):
        config = BuildConfig(
            source_dir="/tmp/src",
            qnx_sdk_root="/opt/qnx",
        )
        assert config.qnx_sdk_root == "/opt/qnx"


class TestQEMUConfig:
    """Test QEMU target configuration"""

    def test_qemu_config_initialization(self):
        config = QEMUConfig(
            host="192.168.1.100",
            port=22,
            username="root",
        )
        assert config.host == "192.168.1.100"
        assert config.port == 22
        assert config.username == "root"

    def test_qemu_config_with_credentials(self):
        config = QEMUConfig(
            host="localhost",
            port=2222,
            username="user",
            password="pass123",
        )
        assert config.password == "pass123"

    def test_qemu_config_with_key_auth(self):
        config = QEMUConfig(
            host="192.168.1.100",
            port=22,
            username="root",
            private_key_path="/home/user/.ssh/id_rsa",
        )
        assert config.private_key_path == "/home/user/.ssh/id_rsa"

    def test_qemu_config_remote_paths(self):
        config = QEMUConfig(
            host="localhost",
            port=22,
            username="root",
            remote_work_dir="/root/resmgr",
            remote_device="/dev/kvstore",
        )
        assert config.remote_work_dir == "/root/resmgr"
        assert config.remote_device == "/dev/kvstore"


class TestBuildCommand:
    """Test build command generation and execution"""

    def test_build_command_initialization(self):
        config = BuildConfig(source_dir="/tmp/src", build_dir="/tmp/build")
        cmd = BuildCommand(config)
        assert cmd.config is config
        assert cmd.build_dir == "/tmp/build"

    def test_build_command_generates_makefile_commands(self):
        config = BuildConfig(
            source_dir="/tmp/src",
            build_dir="/tmp/build",
            compiler="qcc",
        )
        cmd = BuildCommand(config)
        commands = cmd.get_build_commands()
        assert len(commands) > 0
        assert any("qcc" in c for c in commands)

    def test_build_command_includes_flags(self):
        config = BuildConfig(
            source_dir="/tmp/src",
            build_dir="/tmp/build",
            cflags="-Wall -Wextra",
            optimization="O3",
        )
        cmd = BuildCommand(config)
        commands = cmd.get_build_commands()
        combined = " ".join(commands)
        assert "Wall" in combined or "Wextra" in combined or "O3" in combined

    def test_build_command_validates_directories(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = BuildConfig(
                source_dir=tmpdir,
                build_dir=tmpdir,
            )
            cmd = BuildCommand(config)
            is_valid = cmd.validate()
            assert isinstance(is_valid, bool)

    def test_build_command_error_handling(self):
        config = BuildConfig(
            source_dir="/nonexistent/path",
            build_dir="/tmp/build",
        )
        cmd = BuildCommand(config)
        is_valid = cmd.validate()
        assert is_valid is False

    def test_build_command_qnx_environment_checks(self):
        config = BuildConfig(
            source_dir="/tmp/src",
            build_dir="/tmp/build",
            qnx_sdk_root="/opt/qnx",
        )
        cmd = BuildCommand(config)
        checks = cmd.get_environment_checks()
        assert len(checks) > 0
        assert any("source directory" in c.lower() for c in checks)


class TestVerifyCommand:
    """Test verify command for QEMU target"""

    def test_verify_command_initialization(self):
        qemu_config = QEMUConfig(host="localhost", port=22, username="root")
        cmd = VerifyCommand(qemu_config)
        assert cmd.qemu_config is qemu_config

    def test_verify_command_ssh_connectivity_check(self):
        qemu_config = QEMUConfig(host="localhost", port=22, username="root")
        cmd = VerifyCommand(qemu_config)
        check_cmd = cmd.get_connectivity_check()
        assert "ssh" in check_cmd.lower() or "localhost" in check_cmd

    def test_verify_command_scp_file_transfer(self):
        qemu_config = QEMUConfig(host="192.168.1.100", port=22, username="root")
        cmd = VerifyCommand(qemu_config)
        scp_cmd = cmd.get_file_transfer_command(
            local_file="/tmp/test",
            remote_path="/root/test"
        )
        assert "scp" in scp_cmd.lower()
        assert "192.168.1.100" in scp_cmd

    def test_verify_command_remote_execution(self):
        qemu_config = QEMUConfig(host="localhost", port=22, username="root")
        cmd = VerifyCommand(qemu_config)
        exec_cmd = cmd.get_remote_execution_command(
            remote_binary="/root/verify_test",
            timeout=30.0
        )
        assert "ssh" in exec_cmd.lower() or "timeout" in exec_cmd.lower()

    def test_verify_command_device_verification(self):
        qemu_config = QEMUConfig(
            host="localhost",
            port=22,
            username="root",
            remote_device="/dev/kvstore"
        )
        cmd = VerifyCommand(qemu_config)
        device_check = cmd.get_device_check_command()
        assert "/dev/kvstore" in device_check

    def test_verify_command_full_workflow(self):
        qemu_config = QEMUConfig(host="localhost", port=22, username="root")
        cmd = VerifyCommand(qemu_config)
        
        steps = cmd.get_verification_workflow(
            local_binary="/tmp/verify",
            timeout=10.0
        )
        
        assert len(steps) > 0
        assert any("connect" in s.lower() or "ssh" in s.lower() for s in steps)
        assert any("transfer" in s.lower() or "scp" in s.lower() for s in steps)

    def test_verify_command_result_collection(self):
        qemu_config = QEMUConfig(
            host="localhost",
            port=22,
            username="root",
            remote_work_dir="/root/work"
        )
        cmd = VerifyCommand(qemu_config)
        
        collect_cmd = cmd.get_result_collection_command(
            remote_result_file="/root/work/result.json",
            local_output_file="/tmp/result.json"
        )
        
        assert "/root/work/result.json" in collect_cmd
        assert "/tmp/result.json" in collect_cmd

    def test_verify_command_cleanup(self):
        qemu_config = QEMUConfig(host="localhost", port=22, username="root")
        cmd = VerifyCommand(qemu_config)
        
        cleanup_cmd = cmd.get_cleanup_command(
            remote_work_dir="/root/work"
        )
        
        assert "/root/work" in cleanup_cmd
        assert "rm" in cleanup_cmd.lower() or "clean" in cleanup_cmd.lower()
