"""Main GenAI Test Agent that orchestrates test generation, execution, and reporting."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

import yaml

from src.agent.genai_client import GenAIClient
from src.executor.test_runner import TestRunner
from src.models.test_case import TestCase, TestStep, TestSuite
from src.models.test_result import ExecutionSummary
from src.reporter.report_generator import ReportGenerator

logger = logging.getLogger(__name__)


class TestAgent:
    """GenAI-powered API Test Agent.

    Orchestrates the full lifecycle:
    1. Load or generate test cases using GenAI
    2. Execute tests against target APIs
    3. Generate comprehensive reports
    """

    def __init__(
        self,
        config_path: Optional[str] = None,
        api_key: Optional[str] = None,
        model: str = "gpt-4",
    ):
        self.config = self._load_config(config_path) if config_path else {}
        self.genai_client = GenAIClient(
            api_key=api_key or self.config.get("genai", {}).get("api_key"),
            model=model or self.config.get("genai", {}).get("model", "gpt-4"),
        )
        self.runner = TestRunner()
        self.reporter = ReportGenerator()

    @staticmethod
    def _load_config(config_path: str) -> dict:
        """Load configuration from YAML file."""
        path = Path(config_path)
        if not path.exists():
            logger.warning("Config file not found: %s", config_path)
            return {}
        with open(path) as f:
            return yaml.safe_load(f) or {}

    def generate_tests(
        self,
        api_spec_path: str,
        base_url: str,
        module: str,
        rules_path: Optional[str] = None,
        environment: str = "QA",
    ) -> TestSuite:
        """Generate test cases from an API specification using GenAI."""
        api_spec = Path(api_spec_path).read_text()
        rules = Path(rules_path).read_text() if rules_path else ""

        raw_suite = self.genai_client.generate_test_cases(
            api_spec=api_spec,
            base_url=base_url,
            module=module,
            rules=rules,
            environment=environment,
        )

        return self._parse_suite(raw_suite, base_url, environment)

    def load_test_suite(self, test_pack_path: str) -> TestSuite:
        """Load a test suite from a YAML file."""
        path = Path(test_pack_path)
        with open(path) as f:
            data = yaml.safe_load(f)
        return self._parse_suite(data, data.get("base_url", ""), data.get("environment", "QA"))

    def execute(self, suite: TestSuite) -> ExecutionSummary:
        """Execute a test suite and return results."""
        logger.info("Executing test suite: %s (%d test cases)", suite.name, len(suite.test_cases))
        summary = self.runner.run_suite(suite)
        logger.info(
            "Execution complete: %d passed, %d failed, %d skipped",
            summary.passed,
            summary.failed,
            summary.skipped,
        )
        return summary

    def generate_report(
        self,
        summary: ExecutionSummary,
        output_dir: str = "reports",
        formats: Optional[list[str]] = None,
    ) -> list[str]:
        """Generate test execution reports."""
        formats = formats or ["html", "excel"]
        output_paths = []

        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        if "html" in formats:
            html_path = self.reporter.generate_html_report(summary, str(output_path))
            output_paths.append(html_path)
            logger.info("HTML report generated: %s", html_path)

        if "excel" in formats:
            excel_path = self.reporter.generate_excel_report(summary, str(output_path))
            output_paths.append(excel_path)
            logger.info("Excel report generated: %s", excel_path)

        return output_paths

    def run(
        self,
        test_pack_path: str,
        output_dir: str = "reports",
        report_formats: Optional[list[str]] = None,
    ) -> ExecutionSummary:
        """Full pipeline: load tests, execute, and generate reports."""
        suite = self.load_test_suite(test_pack_path)
        summary = self.execute(suite)
        self.generate_report(summary, output_dir, report_formats)
        return summary

    @staticmethod
    def _parse_suite(data: dict, base_url: str, environment: str) -> TestSuite:
        """Parse raw dict data into a TestSuite model."""
        test_cases = []
        for tc_data in data.get("test_cases", []):
            steps = []
            for step_data in tc_data.get("steps", []):
                steps.append(
                    TestStep(
                        order=step_data.get("order", 1),
                        action=step_data.get("action", "GET"),
                        url=step_data.get("url", ""),
                        headers=step_data.get("headers", {}),
                        body=step_data.get("body"),
                        query_params=step_data.get("query_params", {}),
                        expected_status=step_data.get("expected_status", 200),
                        expected_response=step_data.get("expected_response"),
                        extract_variables=step_data.get("extract_variables", {}),
                        validation_rules=step_data.get("validation_rules", []),
                    )
                )
            test_cases.append(
                TestCase(
                    test_case_id=tc_data.get("test_case_id", ""),
                    test_case_name=tc_data.get("test_case_name", ""),
                    module=tc_data.get("module", ""),
                    description=tc_data.get("description", ""),
                    priority=tc_data.get("priority", "medium"),
                    tags=tc_data.get("tags", []),
                    preconditions=tc_data.get("preconditions", []),
                    steps=steps,
                )
            )

        return TestSuite(
            name=data.get("name", "Generated Test Suite"),
            description=data.get("description", ""),
            base_url=base_url or data.get("base_url", ""),
            environment=environment,
            global_headers=data.get("global_headers", {}),
            variables=data.get("variables", {}),
            test_cases=test_cases,
        )
