"""Test case and test suite data models."""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class TestStep(BaseModel):
    """A single step within a test case."""

    order: int = Field(description="Step execution order")
    action: str = Field(description="HTTP method: GET, POST, PUT, DELETE, PATCH")
    url: str = Field(description="API endpoint URL")
    headers: dict[str, str] = Field(default_factory=dict, description="Request headers")
    body: Optional[dict[str, Any]] = Field(default=None, description="Request body (JSON)")
    query_params: dict[str, str] = Field(default_factory=dict, description="Query parameters")
    expected_status: int = Field(default=200, description="Expected HTTP status code")
    expected_response: Optional[dict[str, Any]] = Field(default=None, description="Expected response body fields")
    extract_variables: dict[str, str] = Field(
        default_factory=dict, description="Variables to extract from response (name -> JSONPath)"
    )
    validation_rules: list[str] = Field(default_factory=list, description="Validation rule expressions")


class TestCase(BaseModel):
    """Represents a single API test case."""

    test_case_id: str = Field(description="Unique test case identifier, e.g. TC_001")
    test_case_name: str = Field(description="Human-readable test case name")
    module: str = Field(description="Module/feature being tested")
    description: str = Field(default="", description="Detailed description")
    priority: str = Field(default="medium", description="Priority: high, medium, low")
    tags: list[str] = Field(default_factory=list, description="Tags for filtering")
    preconditions: list[str] = Field(default_factory=list, description="Preconditions")
    steps: list[TestStep] = Field(default_factory=list, description="Ordered test steps")
    cleanup_steps: list[TestStep] = Field(default_factory=list, description="Cleanup steps after test")


class TestSuite(BaseModel):
    """A collection of test cases."""

    name: str = Field(description="Test suite name")
    description: str = Field(default="", description="Suite description")
    base_url: str = Field(description="Base API URL")
    environment: str = Field(default="QA", description="Target environment")
    global_headers: dict[str, str] = Field(default_factory=dict, description="Headers applied to all requests")
    variables: dict[str, str] = Field(default_factory=dict, description="Suite-level variables")
    test_cases: list[TestCase] = Field(default_factory=list, description="Test cases in this suite")
