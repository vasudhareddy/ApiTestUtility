"""GenAI client for test case generation using OpenAI-compatible APIs."""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Optional

from openai import OpenAI

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert API test engineer. Your job is to generate comprehensive API test cases
based on the provided API specification, rules, and context.

For each test case, generate:
1. A unique test_case_id (e.g., TC_001, TC_002)
2. A descriptive test_case_name
3. The module being tested
4. Priority (high, medium, low)
5. Test steps with:
   - HTTP method (GET, POST, PUT, DELETE, PATCH)
   - Endpoint URL (relative path)
   - Headers
   - Request body (if applicable)
   - Expected status code
   - Validation rules for the response

Generate both positive and negative test cases. Include edge cases like:
- Invalid credentials
- Missing required fields
- Boundary values
- Unauthorized access
- Rate limiting scenarios

Output must be valid JSON matching the TestSuite schema."""

GENERATION_PROMPT_TEMPLATE = """Generate API test cases for the following specification:

API Base URL: {base_url}
Module: {module}
Environment: {environment}

API Specification:
{api_spec}

Rules and Constraints:
{rules}

Additional Context:
{context}

Generate a comprehensive test suite with both positive and negative test cases.
Return ONLY valid JSON in this format:
{{
  "name": "test suite name",
  "description": "suite description",
  "base_url": "{base_url}",
  "environment": "{environment}",
  "test_cases": [
    {{
      "test_case_id": "TC_001",
      "test_case_name": "descriptive name",
      "module": "module name",
      "description": "what this tests",
      "priority": "high|medium|low",
      "tags": ["tag1"],
      "steps": [
        {{
          "order": 1,
          "action": "POST",
          "url": "/endpoint",
          "headers": {{"Content-Type": "application/json"}},
          "body": {{}},
          "expected_status": 200,
          "validation_rules": ["response.field == value"]
        }}
      ]
    }}
  ]
}}"""


class GenAIClient:
    """Client for interacting with OpenAI-compatible GenAI APIs."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4",
        base_url: Optional[str] = None,
        temperature: float = 0.3,
    ):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "")
        self.model = model
        self.temperature = temperature

        client_kwargs: dict[str, Any] = {"api_key": self.api_key}
        if base_url:
            client_kwargs["base_url"] = base_url
        self.client = OpenAI(**client_kwargs)

    def generate_test_cases(
        self,
        api_spec: str,
        base_url: str,
        module: str,
        rules: str = "",
        context: str = "",
        environment: str = "QA",
    ) -> dict[str, Any]:
        """Generate test cases from an API specification using GenAI."""
        prompt = GENERATION_PROMPT_TEMPLATE.format(
            base_url=base_url,
            module=module,
            environment=environment,
            api_spec=api_spec,
            rules=rules,
            context=context,
        )

        logger.info("Generating test cases for module: %s", module)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=self.temperature,
                response_format={"type": "json_object"},
            )

            content = response.choices[0].message.content
            if not content:
                raise ValueError("Empty response from GenAI")

            result = json.loads(content)
            logger.info("Generated %d test cases", len(result.get("test_cases", [])))
            return result

        except json.JSONDecodeError as e:
            logger.error("Failed to parse GenAI response as JSON: %s", e)
            raise
        except Exception as e:
            logger.error("GenAI generation failed: %s", e)
            raise

    def analyze_failure(self, test_result: dict[str, Any]) -> str:
        """Use GenAI to analyze a test failure and suggest fixes."""
        prompt = f"""Analyze this API test failure and provide:
1. Root cause analysis
2. Suggested fix
3. Whether this is likely a test issue or an API issue

Test Result:
{json.dumps(test_result, indent=2, default=str)}"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert API test debugger."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
            )
            return response.choices[0].message.content or "No analysis available"
        except Exception as e:
            logger.error("Failure analysis failed: %s", e)
            return f"Analysis unavailable: {e}"
