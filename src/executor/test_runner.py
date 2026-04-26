"""Test runner that orchestrates test suite execution."""

from __future__ import annotations

import logging
import time
from datetime import datetime

from src.executor.api_executor import APIExecutor
from src.models.test_case import TestCase, TestSuite
from src.models.test_result import ExecutionSummary, StepResult, TestResult, TestStatus

logger = logging.getLogger(__name__)


class TestRunner:
    """Runs test suites and collects results."""

    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    def run_suite(self, suite: TestSuite) -> ExecutionSummary:
        """Execute all test cases in a suite."""
        executor = APIExecutor(
            base_url=suite.base_url,
            global_headers=suite.global_headers,
            timeout=self.timeout,
        )
        executor.set_variables(suite.variables)

        results: list[TestResult] = []
        suite_start = time.time()

        for tc in suite.test_cases:
            result = self._run_test_case(executor, tc)
            results.append(result)

        suite_elapsed = time.time() - suite_start
        return self._build_summary(suite, results, suite_elapsed)

    def _run_test_case(self, executor: APIExecutor, test_case: TestCase) -> TestResult:
        """Execute a single test case."""
        logger.info("Running: %s - %s", test_case.test_case_id, test_case.test_case_name)

        result = TestResult(
            test_case_id=test_case.test_case_id,
            test_case_name=test_case.test_case_name,
            module=test_case.module,
            started_at=datetime.now(),
        )

        if not test_case.steps:
            result.status = TestStatus.SKIPPED
            result.comments = "No test steps defined"
            result.completed_at = datetime.now()
            return result

        step_results: list[StepResult] = []
        tc_start = time.time()
        overall_status = TestStatus.PASS

        for step in test_case.steps:
            step_result = executor.execute_step(step)
            step_results.append(step_result)

            if step_result.status == TestStatus.FAIL:
                overall_status = TestStatus.FAIL
                result.error_details = step_result.error_message
                result.comments = f"Failed at step {step.order}: {step_result.error_message}"
                break
            elif step_result.status == TestStatus.ERROR:
                overall_status = TestStatus.ERROR
                result.error_details = step_result.error_message
                result.comments = f"Error at step {step.order}: {step_result.error_message}"
                break

        if overall_status == TestStatus.PASS:
            result.comments = self._generate_pass_comment(test_case)

        result.status = overall_status
        result.step_results = step_results
        result.execution_time_seconds = round(time.time() - tc_start, 2)
        result.completed_at = datetime.now()

        logger.info(
            "  %s: %s (%.2fs)",
            test_case.test_case_id,
            result.status.value,
            result.execution_time_seconds,
        )
        return result

    @staticmethod
    def _generate_pass_comment(test_case: TestCase) -> str:
        """Generate a descriptive comment for passed tests."""
        module = test_case.module.lower()
        name = test_case.test_case_name.lower()

        if "login" in name and "valid" in name and "invalid" not in name:
            return "Login successful"
        elif "login" in name and "invalid" in name:
            return "Error message displayed correctly"
        elif "search" in name:
            return "Search results returned"
        elif "add" in name and "cart" in name:
            return "Product added successfully"
        elif "checkout" in name:
            return "Checkout completed successfully"
        elif "register" in name or "signup" in name:
            return "Registration successful"
        elif "delete" in name:
            return "Resource deleted successfully"
        elif "update" in name:
            return "Resource updated successfully"
        else:
            return f"{module.title()} operation completed successfully"

    @staticmethod
    def _build_summary(
        suite: TestSuite,
        results: list[TestResult],
        elapsed: float,
    ) -> ExecutionSummary:
        """Build an execution summary from results."""
        passed = sum(1 for r in results if r.status == TestStatus.PASS)
        failed = sum(1 for r in results if r.status == TestStatus.FAIL)
        skipped = sum(1 for r in results if r.status == TestStatus.SKIPPED)
        error = sum(1 for r in results if r.status == TestStatus.ERROR)

        minutes = int(elapsed // 60)
        seconds = int(elapsed % 60)
        time_str = f"{minutes} Minutes {seconds} Seconds" if minutes else f"{seconds} Seconds"

        return ExecutionSummary(
            project_name=suite.name,
            total_test_cases=len(results),
            passed=passed,
            failed=failed,
            skipped=skipped,
            error=error,
            total_execution_time=time_str,
            environment=suite.environment,
            executed_by="Automation Rule (AI)",
            test_results=results,
            automation_rule=f"Automation Rule ({len(results)})",
        )
