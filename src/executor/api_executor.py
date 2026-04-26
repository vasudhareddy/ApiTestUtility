"""API request executor with validation and variable extraction."""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any, Optional

import requests

from src.models.test_case import TestStep
from src.models.test_result import StepResult, TestStatus

logger = logging.getLogger(__name__)


class APIExecutor:
    """Executes individual API test steps."""

    def __init__(self, base_url: str = "", global_headers: Optional[dict[str, str]] = None, timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.global_headers = global_headers or {}
        self.timeout = timeout
        self.session = requests.Session()
        self.variables: dict[str, Any] = {}

    def set_variables(self, variables: dict[str, Any]) -> None:
        """Set suite-level variables."""
        self.variables.update(variables)

    def execute_step(self, step: TestStep) -> StepResult:
        """Execute a single test step and return the result."""
        url = self._resolve_variables(self._build_url(step.url))
        headers = {**self.global_headers, **step.headers}
        headers = {k: self._resolve_variables(v) for k, v in headers.items()}

        body = None
        if step.body:
            body = json.loads(self._resolve_variables(json.dumps(step.body)))

        params = {k: self._resolve_variables(v) for k, v in step.query_params.items()} if step.query_params else None

        result = StepResult(
            step_order=step.order,
            action=step.action,
            url=url,
            request_body=body,
        )

        try:
            start_time = time.time()
            response = self.session.request(
                method=step.action,
                url=url,
                headers=headers,
                json=body,
                params=params,
                timeout=self.timeout,
            )
            elapsed_ms = (time.time() - start_time) * 1000

            result.response_status = response.status_code
            result.response_time_ms = round(elapsed_ms, 2)

            try:
                result.response_body = response.json()
            except (json.JSONDecodeError, ValueError):
                result.response_body = {"_raw": response.text[:1000]}

            # Validate status code
            if response.status_code != step.expected_status:
                result.status = TestStatus.FAIL
                result.error_message = (
                    f"Expected status {step.expected_status}, got {response.status_code}"
                )
                return result

            # Validate expected response fields
            if step.expected_response and result.response_body:
                validation_error = self._validate_response(step.expected_response, result.response_body)
                if validation_error:
                    result.status = TestStatus.FAIL
                    result.error_message = validation_error
                    return result

            # Validate rules
            for rule in step.validation_rules:
                rule_error = self._evaluate_rule(rule, result.response_body)
                if rule_error:
                    result.status = TestStatus.FAIL
                    result.error_message = rule_error
                    return result

            # Extract variables
            if step.extract_variables and result.response_body:
                for var_name, json_path in step.extract_variables.items():
                    value = self._extract_value(result.response_body, json_path)
                    if value is not None:
                        self.variables[var_name] = value
                        result.extracted_variables[var_name] = value

            result.status = TestStatus.PASS

        except requests.Timeout:
            result.status = TestStatus.FAIL
            result.error_message = f"Request timed out after {self.timeout}s"
        except requests.ConnectionError as e:
            result.status = TestStatus.FAIL
            result.error_message = f"Connection error: {e}"
        except Exception as e:
            result.status = TestStatus.ERROR
            result.error_message = f"Unexpected error: {e}"

        return result

    def _build_url(self, endpoint: str) -> str:
        """Build full URL from base URL and endpoint."""
        if endpoint.startswith("http://") or endpoint.startswith("https://"):
            return endpoint
        return f"{self.base_url}/{endpoint.lstrip('/')}"

    def _resolve_variables(self, text: str) -> str:
        """Replace {{variable}} placeholders with stored values."""
        def replacer(match: re.Match) -> str:
            var_name = match.group(1).strip()
            return str(self.variables.get(var_name, match.group(0)))

        return re.sub(r"\{\{(.+?)\}\}", replacer, text)

    @staticmethod
    def _validate_response(expected: dict[str, Any], actual: dict[str, Any]) -> str:
        """Validate response body against expected fields."""
        for key, expected_value in expected.items():
            actual_value = actual.get(key)
            if actual_value is None:
                return f"Missing expected field: {key}"
            if actual_value != expected_value:
                return f"Field '{key}': expected {expected_value!r}, got {actual_value!r}"
        return ""

    @staticmethod
    def _extract_value(data: dict[str, Any], json_path: str) -> Any:
        """Extract a value from a dict using a simple dot-notation path."""
        keys = json_path.split(".")
        current = data
        for key in keys:
            if isinstance(current, dict):
                current = current.get(key)
            elif isinstance(current, list) and key.isdigit():
                idx = int(key)
                current = current[idx] if idx < len(current) else None
            else:
                return None
        return current

    @staticmethod
    def _evaluate_rule(rule: str, response_body: Optional[dict[str, Any]]) -> str:
        """Evaluate a simple validation rule against the response."""
        if not response_body:
            return f"Rule '{rule}': no response body to validate"

        # Support simple rules like "response.field == value" or "response.field != null"
        match = re.match(r"response\.(\S+)\s*(==|!=|>|<|>=|<=)\s*(.+)", rule.strip())
        if not match:
            return ""

        field_path, operator, expected_raw = match.groups()
        actual = APIExecutor._extract_value(response_body, field_path)
        expected_raw = expected_raw.strip().strip("'\"")

        if expected_raw == "null":
            expected: Any = None
        elif expected_raw == "true":
            expected = True
        elif expected_raw == "false":
            expected = False
        elif expected_raw.isdigit():
            expected = int(expected_raw)
        else:
            expected = expected_raw

        ops = {
            "==": lambda a, e: a == e,
            "!=": lambda a, e: a != e,
            ">": lambda a, e: a is not None and e is not None and float(a) > float(e),
            "<": lambda a, e: a is not None and e is not None and float(a) < float(e),
            ">=": lambda a, e: a is not None and e is not None and float(a) >= float(e),
            "<=": lambda a, e: a is not None and e is not None and float(a) <= float(e),
        }

        op_func = ops.get(operator)
        if op_func and not op_func(actual, expected):
            return f"Rule failed: {rule} (actual={actual!r})"

        return ""
