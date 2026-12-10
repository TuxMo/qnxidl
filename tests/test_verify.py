"""Verification Suite Enhancements - TAP & JSON Output"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from qnxidl.verify_suite import JSONTestOutput, TAPParser, VerifyFramework


class TestTAPParser:
    """Test TAP (Test Anything Protocol) parsing"""

    def test_tap_parse_simple_pass(self):
        tap_output = "1..1\nok 1 test passes\n"
        parser = TAPParser(tap_output)
        results = parser.parse()
        assert results.total == 1
        assert results.passed == 1
        assert results.failed == 0

    def test_tap_parse_multiple_tests(self):
        tap_output = "1..3\nok 1 first\nok 2 second\nok 3 third\n"
        parser = TAPParser(tap_output)
        results = parser.parse()
        assert results.total == 3
        assert results.passed == 3
        assert results.failed == 0
        assert len(results.tests) == 3

    def test_tap_parse_with_failures(self):
        tap_output = "1..3\nok 1 pass\nnot ok 2 fail\nok 3 pass\n"
        parser = TAPParser(tap_output)
        results = parser.parse()
        assert results.total == 3
        assert results.passed == 2
        assert results.failed == 1
        assert results.tests[1].status == "fail"

    def test_tap_parse_with_skip(self):
        tap_output = "1..3\nok 1 pass\nok 2 skip # SKIP not ready\nok 3 pass\n"
        parser = TAPParser(tap_output)
        results = parser.parse()
        assert results.total == 3
        assert results.skipped == 1

    def test_tap_parse_with_diagnostics(self):
        tap_output = "1..1\nok 1 test\n# This is diagnostic\n"
        parser = TAPParser(tap_output)
        results = parser.parse()
        assert results.total == 1
        assert len(results.diagnostics) > 0

    def test_tap_parse_yaml_blocks(self):
        tap_output = "1..1\nnot ok 1 fail\n  ---\n  message: error msg\n  ...\n"
        parser = TAPParser(tap_output)
        results = parser.parse()
        assert results.failed == 1
        assert results.tests[0].status == "fail"


class TestJSONTestOutput:
    """Test JSON test result output format"""

    def test_json_output_initialization(self):
        output = JSONTestOutput(name="kvstore_test")
        assert output.name == "kvstore_test"
        assert output.timestamp is not None

    def test_json_output_add_test_result(self):
        output = JSONTestOutput(name="test")
        output.add_test("lifecycle", "pass", duration=0.5)
        json_str = output.to_json()
        data = json.loads(json_str)
        assert data["name"] == "test"
        assert len(data["tests"]) == 1
        assert data["tests"][0]["name"] == "lifecycle"

    def test_json_output_multiple_tests(self):
        output = JSONTestOutput(name="test")
        output.add_test("test1", "pass", 0.1)
        output.add_test("test2", "fail", 0.2, error="timeout")
        output.add_test("test3", "skip", 0.0)
        json_str = output.to_json()
        data = json.loads(json_str)
        assert len(data["tests"]) == 3
        assert data["summary"]["total"] == 3
        assert data["summary"]["passed"] == 1
        assert data["summary"]["failed"] == 1

    def test_json_output_summary_calculation(self):
        output = JSONTestOutput(name="test")
        output.add_test("t1", "pass", 0.1)
        output.add_test("t2", "pass", 0.2)
        output.add_test("t3", "fail", 0.1)
        json_str = output.to_json()
        data = json.loads(json_str)
        assert data["summary"]["total"] == 3
        assert data["summary"]["passed"] == 2
        assert data["summary"]["failed"] == 1
        assert data["summary"]["total_duration"] == pytest.approx(0.4, abs=0.01)

    def test_json_output_prettified(self):
        output = JSONTestOutput(name="test")
        output.add_test("t1", "pass", 0.1)
        json_str = output.to_json(pretty=True)
        assert "\n" in json_str
        data = json.loads(json_str)
        assert data["name"] == "test"


class TestVerifyFramework:
    """Test verification test framework"""

    def test_framework_initialization(self):
        fw = VerifyFramework(device="/dev/kvstore", timeout=5.0)
        assert fw.device == "/dev/kvstore"
        assert fw.timeout == 5.0

    def test_framework_lifecycle_tests(self):
        fw = VerifyFramework(device="/dev/test", timeout=1.0)
        tests = fw.generate_lifecycle_tests()
        assert "open" in tests
        assert "close" in tests
        assert "cleanup" in tests

    def test_framework_concurrency_tests(self):
        fw = VerifyFramework(device="/dev/test", timeout=1.0)
        tests = fw.generate_concurrency_tests(num_threads=4)
        assert len(tests) > 0
        assert any("thread" in t.lower() for t in tests)

    def test_framework_stress_tests(self):
        fw = VerifyFramework(device="/dev/test", timeout=5.0)
        tests = fw.generate_stress_tests(iterations=100)
        assert len(tests) > 0

    def test_framework_error_injection_tests(self):
        fw = VerifyFramework(device="/dev/test", timeout=1.0)
        tests = fw.generate_error_injection_tests()
        assert len(tests) > 0
        assert any("error" in t.lower() for t in tests)

    def test_framework_generates_c_code(self):
        fw = VerifyFramework(device="/dev/test", timeout=1.0)
        c_code = fw.generate_c_code()
        assert "#include" in c_code
        assert "int main" in c_code
        assert "pthread_t" in c_code or "thread" in c_code.lower()

    def test_framework_timeout_handling(self):
        fw = VerifyFramework(device="/dev/test", timeout=0.5)
        assert fw.timeout == 0.5
        c_code = fw.generate_c_code()
        assert "timeout" in c_code.lower() or "TIMEOUT" in c_code

    def test_framework_devctl_coverage(self):
        fw = VerifyFramework(device="/dev/test", timeout=1.0)
        fw.add_devctl_verification("GET_STATUS", "in", 4)
        fw.add_devctl_verification("SET_CONFIG", "inout", 8)
        c_code = fw.generate_c_code()
        assert "/dev/test" in c_code
        assert "main" in c_code
