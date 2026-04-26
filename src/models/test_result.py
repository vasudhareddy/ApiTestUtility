"""Test result and execution summary models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class TestStatus(str, Enum):
    """Possible test execution statuses."""

    PASS = "PASS"
    FAIL = "FAIL"
    SKIPPED = "SKIPPED"
    ERROR = "ERROR"


class StepResult(BaseModel):
    """Result of a single test step execution."""

    step_order: int
    action: str
    url: str
    request_body: Optional[dict[str, Any]] = None
    response_status: Optional[int] = None
    response_body: Optional[dict[str, Any]] = None
    response_time_ms: float = 0.0
    status: TestStatus = TestStatus.PASS
    error_message: str = ""
    extracted_variables: dict[str, Any] = Field(default_factory=dict)


class TestResult(BaseModel):
    """Result of executing a single test case."""

    test_case_id: str
    test_case_name: str
    module: str
    status: TestStatus = TestStatus.PASS
    execution_time_seconds: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    step_results: list[StepResult] = Field(default_factory=list)
    comments: str = ""
    error_details: str = ""


class ExecutionSummary(BaseModel):
    """Summary of a complete test execution run."""

    project_name: str = "API Test Utility"
    execution_date: datetime = Field(default_factory=datetime.now)
    total_test_cases: int = 0
    passed: int = 0
    failed: int = 0
    skipped: int = 0
    error: int = 0
    total_execution_time: str = ""
    environment: str = "QA"
    browser: str = "N/A"
    executed_by: str = "Automation Agent"
    test_results: list[TestResult] = Field(default_factory=list)
    automation_rule: str = ""

    @property
    def pass_rate(self) -> float:
        if self.total_test_cases == 0:
            return 0.0
        return (self.passed / self.total_test_cases) * 100

    @property
    def fail_rate(self) -> float:
        if self.total_test_cases == 0:
            return 0.0
        return (self.failed / self.total_test_cases) * 100
