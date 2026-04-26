"""Tests for report generation."""

import os
import tempfile

from src.models.test_result import ExecutionSummary, TestResult, TestStatus
from src.reporter.report_generator import ReportGenerator


def _make_summary() -> ExecutionSummary:
    results = [
        TestResult(
            test_case_id="TC_001",
            test_case_name="Login with valid credentials",
            module="Authentication",
            status=TestStatus.PASS,
            execution_time_seconds=0.5,
            comments="Login successful",
        ),
        TestResult(
            test_case_id="TC_002",
            test_case_name="Login with invalid password",
            module="Authentication",
            status=TestStatus.PASS,
            execution_time_seconds=0.3,
            comments="Error message displayed correctly",
        ),
        TestResult(
            test_case_id="TC_003",
            test_case_name="Search product",
            module="Catalog",
            status=TestStatus.FAIL,
            execution_time_seconds=1.2,
            comments="Search results not returned",
        ),
        TestResult(
            test_case_id="TC_004",
            test_case_name="Add product to cart",
            module="Cart",
            status=TestStatus.PASS,
            execution_time_seconds=0.8,
            comments="Product added successfully",
        ),
        TestResult(
            test_case_id="TC_005",
            test_case_name="Checkout flow",
            module="Order",
            status=TestStatus.SKIPPED,
            execution_time_seconds=0.0,
            comments="Blocked due to checkout dependency",
        ),
    ]

    return ExecutionSummary(
        project_name="API Test Utility",
        total_test_cases=5,
        passed=3,
        failed=1,
        skipped=1,
        total_execution_time="10 Minutes 47 Seconds",
        environment="QA",
        browser="Chrome 133.0",
        executed_by="Automation Rule (5)",
        test_results=results,
    )


class TestReportGenerator:
    def test_generate_html_report(self):
        reporter = ReportGenerator()
        summary = _make_summary()

        with tempfile.TemporaryDirectory() as tmpdir:
            path = reporter.generate_html_report(summary, tmpdir)
            assert os.path.exists(path)
            assert path.endswith(".html")

            content = open(path).read()
            assert "Test Execution Report" in content
            assert "TC_001" in content
            assert "Login with valid credentials" in content
            assert "PASS" in content
            assert "FAIL" in content
            assert "SKIPPED" in content

    def test_generate_excel_report(self):
        reporter = ReportGenerator()
        summary = _make_summary()

        with tempfile.TemporaryDirectory() as tmpdir:
            path = reporter.generate_excel_report(summary, tmpdir)
            assert os.path.exists(path)
            assert path.endswith(".xlsx")
