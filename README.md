# API Test Utility — GenAI-Powered API Test Agent

An intelligent, GenAI-powered API testing framework that automates test case generation, execution, and reporting. Leverage large language models to generate comprehensive API test suites from specifications, execute them against live endpoints, and produce detailed execution reports.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    API Test Agent (Orchestrator)                 │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────────────┐  │
│  │  GenAI Client │  │ Test Runner  │  │   Report Generator    │  │
│  │              │  │              │  │                       │  │
│  │ - OpenAI API │  │ - Sequential │  │ - HTML (Jinja2)      │  │
│  │ - Test Gen   │  │   Execution  │  │ - Excel (openpyxl)   │  │
│  │ - Failure    │  │ - Variable   │  │ - Console (Rich)     │  │
│  │   Analysis   │  │   Chaining   │  │                       │  │
│  └──────┬───────┘  └──────┬───────┘  └───────────┬───────────┘  │
│         │                 │                       │              │
│  ┌──────▼─────────────────▼───────────────────────▼───────────┐  │
│  │                    Data Models (Pydantic)                   │  │
│  │  TestCase · TestSuite · TestResult · ExecutionSummary       │  │
│  └────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
         │                    │
         ▼                    ▼
  ┌──────────────┐    ┌──────────────┐
  │  API Spec /  │    │  Target API  │
  │  Rules YAML  │    │  Endpoints   │
  └──────────────┘    └──────────────┘
```

### Components

| Component | Purpose |
|-----------|---------|
| **Test Agent** (`src/agent/test_agent.py`) | Main orchestrator — loads/generates tests, runs them, produces reports |
| **GenAI Client** (`src/agent/genai_client.py`) | Interfaces with OpenAI (or compatible) APIs for test generation and failure analysis |
| **API Executor** (`src/executor/api_executor.py`) | Executes individual HTTP requests with validation, variable extraction, and rule evaluation |
| **Test Runner** (`src/executor/test_runner.py`) | Orchestrates sequential test case execution and collects results |
| **Report Generator** (`src/reporter/report_generator.py`) | Generates HTML and Excel reports from execution results |
| **Data Models** (`src/models/`) | Pydantic models for TestCase, TestSuite, TestResult, ExecutionSummary |

---

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/vasudhareddy/ApiTestUtility.git
cd ApiTestUtility

# Install dependencies
pip install -r requirements.txt

# Or install as package (editable)
pip install -e ".[dev]"
```

### Run Sample Tests

```bash
# Execute the e-commerce sample test pack
python -m src.main run sample_test_packs/ecommerce_api/test_pack.yaml

# Validate a test pack without executing
python -m src.main validate sample_test_packs/ecommerce_api/test_pack.yaml

# Generate tests from an API spec (requires OpenAI API key)
export OPENAI_API_KEY=your-key
python -m src.main generate api_spec.yaml --base-url https://api.example.com --module Authentication
```

### CLI Commands

| Command | Description |
|---------|-------------|
| `run <test_pack>` | Execute a test pack and generate reports |
| `generate <api_spec>` | Generate test cases from API spec using GenAI |
| `validate <test_pack>` | Validate a test pack file without executing |

Options:
- `-o, --output <dir>` — Output directory for reports (default: `reports/`)
- `-f, --format <fmt>` — Report format: `html`, `excel` (can specify multiple)
- `-c, --config <path>` — Path to config.yaml
- `-v, --verbose` — Enable debug logging

---

## Test Pack Format (YAML)

Test packs define test suites in a declarative YAML format:

```yaml
name: "My API Test Suite"
description: "Tests for the User API"
base_url: "https://api.example.com/v1"
environment: "QA"

global_headers:
  Content-Type: "application/json"

variables:
  admin_email: "admin@example.com"
  admin_password: "password123"

test_cases:
  - test_case_id: "TC_001"
    test_case_name: "User Login with valid credentials"
    module: "Authentication"
    priority: "high"
    tags: ["auth", "positive"]
    steps:
      - order: 1
        action: "POST"
        url: "/auth/login"
        body:
          email: "{{admin_email}}"
          password: "{{admin_password}}"
        expected_status: 200
        extract_variables:
          auth_token: "token"
        validation_rules:
          - "response.token != null"
```

### Test Step Fields

| Field | Type | Description |
|-------|------|-------------|
| `order` | int | Step execution order |
| `action` | string | HTTP method: GET, POST, PUT, DELETE, PATCH |
| `url` | string | API endpoint (relative to base_url) |
| `headers` | dict | Request headers |
| `body` | dict | JSON request body |
| `query_params` | dict | URL query parameters |
| `expected_status` | int | Expected HTTP status code |
| `expected_response` | dict | Expected response fields (exact match) |
| `extract_variables` | dict | Variables to extract from response (name → JSONPath) |
| `validation_rules` | list | Rule expressions to evaluate against response |

### Variable Substitution

Use `{{variable_name}}` syntax in any string field. Variables can be:
- Defined in `variables` at suite level
- Extracted from previous step responses via `extract_variables`

### Validation Rules

Simple rule expressions evaluated against the response body:

```yaml
validation_rules:
  - "response.token != null"          # Field is not null
  - "response.status == active"       # Exact match
  - "response.count > 0"             # Numeric comparison
  - "response.items != null"          # Field exists
```

Supported operators: `==`, `!=`, `>`, `<`, `>=`, `<=`

---

## Rule Format

Rules define constraints for test generation and validation:

```yaml
rules:
  - name: "auth_token_required"
    description: "All authenticated endpoints must include a Bearer token"
    module: "Authentication"
    type: "header_validation"       # header_validation, input_validation,
                                     # response_validation, security,
                                     # performance, functional, business_logic
    condition: "Authorization header must be present"
    severity: "high"                 # critical, high, medium, low
```

See `config/rules/sample_rules.yaml` for a complete example.

---

## GenAI Test Generation

The agent can automatically generate test cases from API specifications:

1. **Provide an API specification** (OpenAPI/Swagger YAML, or plain text description)
2. **Optionally provide rules** that constrain test generation
3. **The GenAI engine** generates comprehensive positive and negative test cases

```bash
# Set your OpenAI API key
export OPENAI_API_KEY=sk-...

# Generate tests
python -m src.main generate openapi_spec.yaml \
  --base-url https://api.example.com/v1 \
  --module Authentication \
  --rules config/rules/sample_rules.yaml \
  --output generated_tests.yaml
```

The generated test pack is saved as YAML and can be edited, validated, and executed like any manual test pack.

---

## Reports

### HTML Report

The HTML report includes:
- **Execution Summary** — visual bar chart of passed/failed/skipped
- **Execution Details** — total cases, time, environment, browser, executor
- **Results by Status** — separate tables for Passed, Failed, Skipped, and Error

### Excel Report

The Excel report (`.xlsx`) provides the same data in a spreadsheet format with:
- Color-coded status cells
- Formatted headers and sections
- Suitable for sharing with stakeholders

Reports are saved to the `reports/` directory by default.

---

## Configuration

Edit `config/config.yaml`:

```yaml
genai:
  api_key: ""                  # Or set OPENAI_API_KEY env var
  model: "gpt-4"
  temperature: 0.3

execution:
  timeout: 30
  retry_count: 0

reporting:
  output_dir: "reports"
  formats: [html, excel]
```

---

## Sample Test Packs

| Pack | Location | Description |
|------|----------|-------------|
| E-Commerce API | `sample_test_packs/ecommerce_api/` | Auth, Catalog, Cart, Order modules |
| Authentication API | `sample_test_packs/auth_api/` | Registration, Login, Token, Password flows |

---

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest -v

# Run linter
ruff check src/ tests/

# Run type checker
mypy src/
```

---

## Project Structure

```
ApiTestUtility/
├── README.md                          # This documentation
├── pyproject.toml                     # Project config and dependencies
├── requirements.txt                   # Pip dependencies
├── .env.example                       # Environment variable template
├── config/
│   ├── config.yaml                    # Application configuration
│   └── rules/
│       └── sample_rules.yaml          # Sample validation rules
├── src/
│   ├── __init__.py
│   ├── main.py                        # CLI entry point
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── test_agent.py              # Main test agent orchestrator
│   │   └── genai_client.py            # GenAI (OpenAI) integration
│   ├── executor/
│   │   ├── __init__.py
│   │   ├── api_executor.py            # HTTP request executor
│   │   └── test_runner.py             # Test suite runner
│   ├── reporter/
│   │   ├── __init__.py
│   │   ├── report_generator.py        # HTML & Excel report generation
│   │   └── templates/
│   │       └── report_template.html   # Jinja2 HTML report template
│   ├── models/
│   │   ├── __init__.py
│   │   ├── test_case.py               # TestCase, TestSuite models
│   │   └── test_result.py             # TestResult, ExecutionSummary models
│   └── utils/
│       ├── __init__.py
│       └── helpers.py                 # YAML loader, logging setup
├── sample_test_packs/
│   ├── ecommerce_api/
│   │   ├── test_pack.yaml             # E-commerce test cases
│   │   └── rules.yaml                 # E-commerce validation rules
│   └── auth_api/
│       ├── test_pack.yaml             # Authentication test cases
│       └── rules.yaml                 # Authentication rules
├── tests/
│   ├── __init__.py
│   ├── test_models.py                 # Model unit tests
│   ├── test_executor.py               # Executor unit tests
│   └── test_reporter.py               # Report generation tests
└── reports/                           # Generated reports (gitignored)
```

---

## License

MIT
