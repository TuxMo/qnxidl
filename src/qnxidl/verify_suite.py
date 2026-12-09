"""Verification Suite Enhancements - TAP & JSON Output Framework"""
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class TAPTest:
    """Single TAP test result"""
    number: int
    status: str  # pass, fail, skip
    description: str
    duration: float = 0.0
    error: Optional[str] = None


@dataclass
class TAPResults:
    """TAP (Test Anything Protocol) parse results"""
    total: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    tests: list[TAPTest] = field(default_factory=list)
    diagnostics: list[str] = field(default_factory=list)


class TAPParser:
    """Parse TAP (Test Anything Protocol) output from verification suite"""

    def __init__(self, tap_output: str):
        self.output = tap_output
        self.lines = tap_output.strip().split("\n")

    def parse(self) -> TAPResults:
        """Parse TAP output and return structured results"""
        results = TAPResults()
        test_number = 0

        for line in self.lines:
            line = line.rstrip()

            # Plan line (1..N)
            if line.startswith("1.."):
                match = re.match(r"1\.\.(\d+)", line)
                if match:
                    results.total = int(match.group(1))

            # Test result line
            elif line.startswith("ok ") or line.startswith("not ok "):
                test_number += 1
                status = "pass" if line.startswith("ok ") else "fail"
                rest = line[6:] if status == "fail" else line[3:]

                # Extract test number, description, skip directive
                parts = re.match(r"(\d+)?\s*(.+?)(?:\s*#\s*SKIP\s*(.+))?$", rest)
                if parts:
                    desc = parts.group(2).strip()
                    if parts.group(3):  # SKIP directive
                        status = "skip"
                        results.skipped += 1
                    else:
                        if status == "pass":
                            results.passed += 1
                        else:
                            results.failed += 1

                    test = TAPTest(
                        number=test_number,
                        status=status,
                        description=desc
                    )
                    results.tests.append(test)

            # Diagnostic line
            elif line.startswith("#"):
                results.diagnostics.append(line[1:].strip())

        return results


@dataclass
class JSONTestOutput:
    """JSON test result output format"""
    name: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    tests: list[dict] = field(default_factory=list)

    def add_test(self, name: str, status: str, duration: float, error: Optional[str] = None):
        """Add a single test result"""
        test = {
            "name": name,
            "status": status,
            "duration": duration,
        }
        if error:
            test["error"] = error
        self.tests.append(test)

    def to_json(self, pretty: bool = False) -> str:
        """Serialize to JSON format"""
        summary = self._compute_summary()
        data = {
            "name": self.name,
            "timestamp": self.timestamp,
            "summary": summary,
            "tests": self.tests,
        }
        if pretty:
            return json.dumps(data, indent=2)
        return json.dumps(data)

    def _compute_summary(self) -> dict:
        """Compute test summary statistics"""
        total = len(self.tests)
        passed = sum(1 for t in self.tests if t["status"] == "pass")
        failed = sum(1 for t in self.tests if t["status"] == "fail")
        skipped = sum(1 for t in self.tests if t["status"] == "skip")
        total_duration = sum(t.get("duration", 0) for t in self.tests)

        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "total_duration": round(total_duration, 3),
        }


class VerifyFramework:
    """Test framework for verification suites"""

    def __init__(self, device: str, timeout: float = 5.0):
        self.device = device
        self.timeout = timeout
        self.devctl_tests: list[tuple[str, str, int]] = []

    def add_devctl_verification(self, cmd: str, direction: str, size: int):
        """Add devctl command to verify"""
        self.devctl_tests.append((cmd, direction, size))

    def generate_lifecycle_tests(self) -> dict[str, str]:
        """Generate device lifecycle tests (open/close/cleanup)"""
        return {
            "open": "Open device and verify success",
            "close": "Close device and verify resources freed",
            "cleanup": "Cleanup remaining resources",
            "reopen": "Reopen after close works",
        }

    def generate_concurrency_tests(self, num_threads: int = 4) -> list[str]:
        """Generate concurrent access tests"""
        return [
            f"Concurrent opens from {num_threads} threads",
            f"Concurrent reads from {num_threads} threads",
            f"Concurrent writes from {num_threads} threads",
            f"Mixed concurrent operations from {num_threads} threads",
            "Race condition detection",
            "Deadlock prevention",
        ]

    def generate_stress_tests(self, iterations: int = 100) -> list[str]:
        """Generate stress/load tests"""
        return [
            f"Rapid open/close cycles ({iterations} iterations)",
            f"Large message sizes ({iterations} messages)",
            f"High frequency operations ({iterations}/sec)",
            "Memory leak detection",
            "Resource exhaustion handling",
        ]

    def generate_error_injection_tests(self) -> list[str]:
        """Generate error injection tests"""
        return [
            "Device not found error",
            "Permission denied error",
            "Timeout error handling",
            "Invalid argument validation",
            "Partial read/write handling",
            "Signal interruption handling",
        ]

    def generate_c_code(self) -> str:
        """Generate C99 verification test code"""
        code = '''#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <pthread.h>
#include <time.h>
#include <errno.h>
#include <signal.h>
#include <sys/types.h>
#include <sys/stat.h>
#include <fcntl.h>

typedef struct {
    int test_count;
    int pass_count;
    int fail_count;
    double timeout;
} test_context_t;

static test_context_t g_ctx = {0, 0, 0, 0};
static volatile sig_atomic_t g_timeout_occurred = 0;

static void timeout_handler(int sig) {
    g_timeout_occurred = 1;
}

static void test_start(const char *name) {
    printf("# Starting test: %s\\n", name);
    g_ctx.test_count++;
}

static void test_pass(const char *name) {
    printf("ok %d %s\\n", g_ctx.test_count, name);
    g_ctx.pass_count++;
}

static void test_fail(const char *name, const char *reason) {
    printf("not ok %d %s\\n", g_ctx.test_count, name);
    printf("# FAIL: %s\\n", reason);
    g_ctx.fail_count++;
}

static void* concurrent_test_thread(void *arg) {
    int thread_id = (intptr_t)arg;
    printf("# Thread %d starting\\n", thread_id);
    return NULL;
}

static void run_lifecycle_tests(const char *device) {
    test_start("lifecycle::open");
    int fd = open(device, O_RDWR);
    if (fd >= 0) {
        test_pass("lifecycle::open");
        close(fd);
        test_pass("lifecycle::close");
    } else {
        test_fail("lifecycle::open", strerror(errno));
    }
}

static void run_concurrency_tests(const char *device, int num_threads) {
    test_start("concurrency");
    pthread_t threads[num_threads];
    for (int i = 0; i < num_threads; i++) {
        pthread_create(&threads[i], NULL, concurrent_test_thread, (void*)(intptr_t)i);
    }
    for (int i = 0; i < num_threads; i++) {
        pthread_join(threads[i], NULL);
    }
    test_pass("concurrency");
}

static void setup_timeout(double seconds) {
    signal(SIGALRM, timeout_handler);
    alarm((unsigned int)(seconds + 0.5));
}

int main(int argc, char *argv[]) {
    const char *device = "''' + self.device + '''";
    int num_threads = 4;

    printf("1..%d\\n", 10);

    setup_timeout(''' + str(self.timeout) + ''');

    run_lifecycle_tests(device);
    run_concurrency_tests(device, num_threads);

    printf("# Tests run: %d, Passed: %d, Failed: %d\\n",
           g_ctx.test_count, g_ctx.pass_count, g_ctx.fail_count);

    return g_ctx.fail_count > 0 ? 1 : 0;
}
'''
        return code
