"""Tests for API executor and test runner."""

from unittest.mock import MagicMock, patch

from src.executor.api_executor import APIExecutor
from src.executor.test_runner import TestRunner
from src.models.test_case import TestCase, TestStep, TestSuite
from src.models.test_result import TestStatus


class TestAPIExecutor:
    def test_build_url_relative(self):
        executor = APIExecutor(base_url="https://api.example.com")
        assert executor._build_url("/users") == "https://api.example.com/users"

    def test_build_url_absolute(self):
        executor = APIExecutor(base_url="https://api.example.com")
        assert executor._build_url("https://other.com/test") == "https://other.com/test"

    def test_resolve_variables(self):
        executor = APIExecutor()
        executor.variables = {"name": "John", "id": "123"}
        assert executor._resolve_variables("Hello {{name}}, ID={{id}}") == "Hello John, ID=123"

    def test_resolve_variables_missing(self):
        executor = APIExecutor()
        assert executor._resolve_variables("Hello {{name}}") == "Hello {{name}}"

    def test_validate_response_pass(self):
        expected = {"name": "John", "active": True}
        actual = {"name": "John", "active": True, "extra": "field"}
        assert APIExecutor._validate_response(expected, actual) == ""

    def test_validate_response_missing_field(self):
        expected = {"name": "John"}
        actual = {"age": 30}
        assert "Missing expected field" in APIExecutor._validate_response(expected, actual)

    def test_validate_response_wrong_value(self):
        expected = {"name": "John"}
        actual = {"name": "Jane"}
        assert "expected" in APIExecutor._validate_response(expected, actual)

    def test_extract_value_simple(self):
        data = {"user": {"name": "John", "id": 1}}
        assert APIExecutor._extract_value(data, "user.name") == "John"
        assert APIExecutor._extract_value(data, "user.id") == 1

    def test_extract_value_nested(self):
        data = {"a": {"b": {"c": "deep"}}}
        assert APIExecutor._extract_value(data, "a.b.c") == "deep"

    def test_extract_value_missing(self):
        data = {"user": {"name": "John"}}
        assert APIExecutor._extract_value(data, "user.missing") is None

    def test_evaluate_rule_pass(self):
        body = {"status": "active", "count": 5}
        assert APIExecutor._evaluate_rule("response.status == active", body) == ""
        assert APIExecutor._evaluate_rule("response.count > 3", body) == ""

    def test_evaluate_rule_fail(self):
        body = {"status": "inactive"}
        result = APIExecutor._evaluate_rule("response.status == active", body)
        assert "Rule failed" in result

    def test_evaluate_rule_not_null(self):
        body = {"token": "abc123"}
        assert APIExecutor._evaluate_rule("response.token != null", body) == ""

    @patch("src.executor.api_executor.requests.Session.request")
    def test_execute_step_success(self, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"success": True, "token": "abc"}
        mock_request.return_value = mock_response

        executor = APIExecutor(base_url="https://api.example.com")
        step = TestStep(
            order=1,
            action="POST",
            url="/auth/login",
            body={"email": "test@test.com"},
            expected_status=200,
        )

        result = executor.execute_step(step)
        assert result.status == TestStatus.PASS
        assert result.response_status == 200

    @patch("src.executor.api_executor.requests.Session.request")
    def test_execute_step_wrong_status(self, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.json.return_value = {"error": "Internal Server Error"}
        mock_request.return_value = mock_response

        executor = APIExecutor(base_url="https://api.example.com")
        step = TestStep(
            order=1,
            action="GET",
            url="/health",
            expected_status=200,
        )

        result = executor.execute_step(step)
        assert result.status == TestStatus.FAIL
        assert "Expected status 200, got 500" in result.error_message


class TestTestRunner:
    def test_run_empty_test_case(self):
        runner = TestRunner()
        suite = TestSuite(
            name="Empty Suite",
            base_url="https://api.example.com",
            test_cases=[
                TestCase(
                    test_case_id="TC_001",
                    test_case_name="Empty test",
                    module="Test",
                    steps=[],
                ),
            ],
        )

        summary = runner.run_suite(suite)
        assert summary.total_test_cases == 1
        assert summary.skipped == 1

    @patch("src.executor.api_executor.requests.Session.request")
    def test_run_suite_with_passing_test(self, mock_request):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"success": True}
        mock_request.return_value = mock_response

        runner = TestRunner()
        suite = TestSuite(
            name="Test Suite",
            base_url="https://api.example.com",
            test_cases=[
                TestCase(
                    test_case_id="TC_001",
                    test_case_name="Passing test",
                    module="Auth",
                    steps=[
                        TestStep(order=1, action="GET", url="/health", expected_status=200),
                    ],
                ),
            ],
        )

        summary = runner.run_suite(suite)
        assert summary.total_test_cases == 1
        assert summary.passed == 1
        assert summary.failed == 0
