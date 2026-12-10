"""Build System & QEMU Automation Framework"""

from dataclasses import dataclass
from pathlib import Path


@dataclass
class BuildConfig:
    """Build configuration"""

    source_dir: str
    build_dir: str = "/tmp/build"  # nosec B108
    target_arch: str = "x86_64"
    optimization: str = "O2"
    debug_symbols: bool = True
    compiler: str = "gcc"
    cflags: str = ""
    qnx_sdk_root: str | None = None


@dataclass
class QEMUConfig:
    """QEMU target configuration"""

    host: str
    port: int = 22
    username: str = "root"
    password: str | None = None
    private_key_path: str | None = None
    remote_work_dir: str = "/root/work"
    remote_device: str = "/dev/resmgr"
    timeout: float = 30.0


class BuildCommand:
    """Generate and manage build commands"""

    def __init__(self, config: BuildConfig):
        self.config = config
        self.build_dir = config.build_dir

    def get_build_commands(self) -> list[str]:
        """Get list of build commands"""
        commands = []

        if self.config.compiler == "qcc":
            # QNX compiler invocation
            cflags = self.config.cflags or "-Wall"
            opt_flag = f"-{self.config.optimization}"
            debug_flag = "-g" if self.config.debug_symbols else ""

            cmd = f"{self.config.compiler} {cflags} {opt_flag} {debug_flag}"
            commands.append(cmd)
        else:
            # Standard GCC
            cflags = self.config.cflags or "-Wall"
            opt_flag = f"-{self.config.optimization}"
            debug_flag = "-g" if self.config.debug_symbols else ""

            cmd = f"{self.config.compiler} {cflags} {opt_flag} {debug_flag}"
            commands.append(cmd)

        return commands

    def validate(self) -> bool:
        """Validate build configuration"""
        source_path = Path(self.config.source_dir)
        if not source_path.exists():
            return False

        try:
            build_path = Path(self.config.build_dir)
            build_path.mkdir(parents=True, exist_ok=True)
        except OSError:
            return False
        else:
            return True

    def get_environment_checks(self) -> list[str]:
        """Get environment checks before build"""
        checks = []

        if self.config.compiler == "qcc":
            checks.append("Check QNX environment variables")
            checks.append("Check qcc compiler availability")
            if self.config.qnx_sdk_root:
                checks.append(f"Check QNX_SDK_ROOT={self.config.qnx_sdk_root}")

        checks.append(f"Check source directory: {self.config.source_dir}")
        checks.append(f"Check build directory writable: {self.config.build_dir}")

        return checks


class VerifyCommand:
    """Manage verification on remote QEMU target"""

    def __init__(self, qemu_config: QEMUConfig):
        self.qemu_config = qemu_config

    def get_connectivity_check(self) -> str:
        """Get SSH connectivity check command"""
        auth = self._get_auth_params()
        return (
            f"ssh {auth} {self.qemu_config.username}@{self.qemu_config.host} "
            f"-p {self.qemu_config.port} 'echo ok'"
        )

    def get_file_transfer_command(self, local_file: str, remote_path: str) -> str:
        """Get SCP file transfer command"""
        auth = self._get_auth_params()
        remote_dest = (
            f"{self.qemu_config.username}@{self.qemu_config.host}:{remote_path}"
        )
        return f"scp {auth} -P {self.qemu_config.port} {local_file} {remote_dest}"

    def get_remote_execution_command(
        self, remote_binary: str, timeout: float = 30.0
    ) -> str:
        """Get remote binary execution command"""
        auth = self._get_auth_params()
        ssh_cmd = (
            f"ssh {auth} {self.qemu_config.username}@{self.qemu_config.host} "
            f"-p {self.qemu_config.port}"
        )
        return f"timeout {timeout} {ssh_cmd} '{remote_binary}'"

    def get_device_check_command(self) -> str:
        """Check if remote device exists"""
        auth = self._get_auth_params()
        ssh_cmd = (
            f"ssh {auth} {self.qemu_config.username}@{self.qemu_config.host} "
            f"-p {self.qemu_config.port}"
        )
        return (
            f"{ssh_cmd} 'test -e {self.qemu_config.remote_device} "
            "&& echo exists || echo missing'"
        )

    def get_verification_workflow(self, local_binary: str, timeout: float) -> list[str]:
        """Get complete verification workflow steps"""
        steps = []

        steps.append(self.get_connectivity_check())
        steps.append(self.get_device_check_command())

        remote_binary_path = f"{self.qemu_config.remote_work_dir}/verify_test"
        steps.append(self.get_file_transfer_command(local_binary, remote_binary_path))

        steps.append(self.get_remote_execution_command(remote_binary_path, timeout))

        steps.append(
            self.get_result_collection_command(
                f"{self.qemu_config.remote_work_dir}/result.json",
                "/tmp/qnxidl-result.json",  # nosec B108
            )
        )

        return steps

    def get_result_collection_command(
        self, remote_result_file: str, local_output_file: str
    ) -> str:
        """Get command to collect test results"""
        auth = self._get_auth_params()
        remote_src = (
            f"{self.qemu_config.username}@{self.qemu_config.host}:{remote_result_file}"
        )
        return f"scp {auth} -P {self.qemu_config.port} {remote_src} {local_output_file}"

    def get_cleanup_command(self, remote_work_dir: str) -> str:
        """Get cleanup command for remote"""
        auth = self._get_auth_params()
        ssh_cmd = (
            f"ssh {auth} {self.qemu_config.username}@{self.qemu_config.host} "
            f"-p {self.qemu_config.port}"
        )
        return f"{ssh_cmd} 'rm -rf {remote_work_dir}/*'"

    def _get_auth_params(self) -> str:
        """Get SSH authentication parameters"""
        if self.qemu_config.private_key_path:
            return f"-i {self.qemu_config.private_key_path}"
        return ""
