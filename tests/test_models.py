"""Tests for data models."""

from src.models.test_case import TestCase, TestStep, TestSuite
from src.models.test_result import ExecutionSummary, StepResult, TestResult, TestStatus


class TestTestCaseModel:
    def test_create_test_step(self):
        step = TestStep(
            order=1,
            action="POST",
            url="/auth/login",
            headers={"Content-Type": "application/json"},
            body={"email": "test@example.com", "password": "pass"},
            expected_status=200,
        )
        assert step.order == 1
        assert step.action == "POST"
        assert step.url == "/auth/login"
        assert step.expected_status == 200

    def test_create_test_case(self):
        tc = TestCase(
            test_case_id="TC_001",
            test_case_name="Login test",
            module="Authentication",
            priority="high",
            steps=[
                TestStep(order=1, action="POST", url="/auth/login", expected_status=200),
            ],
        )
        assert tc.test_case_id == "TC_001"
        assert tc.module == "Authentication"
        assert len(tc.steps) == 1

    def test_create_test_suite(self):
        suite = TestSuite(
            name="Test Suite",
            base_url="https://api.example.com",
            test_cases=[
                TestCase(
                    test_case_id="TC_001",
                    test_case_name="Test",
                    module="Auth",
                ),
            ],
        )
        assert suite.name == "Test Suite"
        assert len(suite.test_cases) == 1


class TestTestResultModel:
    def test_test_status_values(self):
        assert TestStatus.PASS.value == "PASS"
        assert TestStatus.FAIL.value == "FAIL"
        assert TestStatus.SKIPPED.value == "SKIPPED"
        assert TestStatus.ERROR.value == "ERROR"

    def test_create_step_result(self):
        result = StepResult(
            step_order=1,
            action="POST",
            url="/auth/login",
            response_status=200,
            response_time_ms=150.5,
            status=TestStatus.PASS,
        )
        assert result.status == TestStatus.PASS
        assert result.response_time_ms == 150.5

    def test_create_test_result(self):
        result = TestResult(
            test_case_id="TC_001",
            test_case_name="Login test",
            module="Authentication",
            status=TestStatus.PASS,
            execution_time_seconds=1.5,
            comments="Login successful",
        )
        assert result.status == TestStatus.PASS
        assert result.comments == "Login successful"

    def test_execution_summary(self):
        summary = ExecutionSummary(
            project_name="Test Project",
            total_test_cases=5,
            passed=3,
            failed=1,
            skipped=1,
        )
        assert summary.total_test_cases == 5
        assert summary.pass_rate == 60.0
        assert summary.fail_rate == 20.0

    def test_execution_summary_zero_tests(self):
        summary = ExecutionSummary(total_test_cases=0)
        assert summary.pass_rate == 0.0
        assert summary.fail_rate == 0.0
