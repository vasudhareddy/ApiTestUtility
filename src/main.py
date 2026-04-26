"""CLI entry point for the GenAI-powered API Test Agent."""

from __future__ import annotations

import sys

import click
from rich.console import Console
from rich.table import Table

from src.agent.test_agent import TestAgent
from src.models.test_result import TestStatus
from src.utils.helpers import setup_logging

console = Console()


@click.group()
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose logging")
def cli(verbose: bool) -> None:
    """GenAI-powered API Test Agent - Automated API testing with intelligent test generation."""
    setup_logging(level="DEBUG" if verbose else "INFO")


@cli.command()
@click.argument("test_pack", type=click.Path(exists=True))
@click.option("--output", "-o", default="reports", help="Output directory for reports")
@click.option("--format", "-f", "formats", multiple=True, default=["html", "excel"], help="Report formats")
@click.option("--config", "-c", default=None, help="Path to config.yaml")
def run(test_pack: str, output: str, formats: tuple[str, ...], config: str | None) -> None:
    """Execute a test pack and generate reports."""
    console.print("\n[bold blue]API Test Agent[/bold blue] - Starting test execution\n")

    agent = TestAgent(config_path=config)
    summary = agent.run(test_pack, output, list(formats))

    _print_summary(summary)

    report_paths = agent.generate_report(summary, output, list(formats))
    console.print("\n[bold]Reports generated:[/bold]")
    for path in report_paths:
        console.print(f"  [green]{path}[/green]")


@cli.command()
@click.argument("api_spec", type=click.Path(exists=True))
@click.option("--base-url", "-u", required=True, help="Base API URL")
@click.option("--module", "-m", required=True, help="Module name")
@click.option("--rules", "-r", default=None, help="Path to rules file")
@click.option("--output", "-o", default="generated_tests.yaml", help="Output file for generated tests")
@click.option("--config", "-c", default=None, help="Path to config.yaml")
@click.option("--api-key", "-k", default=None, help="OpenAI API key")
def generate(
    api_spec: str,
    base_url: str,
    module: str,
    rules: str | None,
    output: str,
    config: str | None,
    api_key: str | None,
) -> None:
    """Generate test cases from an API specification using GenAI."""
    console.print("\n[bold blue]API Test Agent[/bold blue] - Generating test cases\n")

    agent = TestAgent(config_path=config, api_key=api_key)
    suite = agent.generate_tests(api_spec, base_url, module, rules)

    import yaml

    with open(output, "w") as f:
        yaml.dump(suite.model_dump(), f, default_flow_style=False, sort_keys=False)

    console.print(f"[green]Generated {len(suite.test_cases)} test cases -> {output}[/green]")


@cli.command()
@click.argument("test_pack", type=click.Path(exists=True))
@click.option("--config", "-c", default=None, help="Path to config.yaml")
def validate(test_pack: str, config: str | None) -> None:
    """Validate a test pack file without executing."""
    console.print("\n[bold blue]API Test Agent[/bold blue] - Validating test pack\n")

    try:
        agent = TestAgent(config_path=config)
        suite = agent.load_test_suite(test_pack)
        console.print(f"[green]Valid test suite: {suite.name}[/green]")
        console.print(f"  Test cases: {len(suite.test_cases)}")
        console.print(f"  Base URL: {suite.base_url}")
        console.print(f"  Environment: {suite.environment}")

        for tc in suite.test_cases:
            steps_info = f"{len(tc.steps)} steps" if tc.steps else "[yellow]no steps[/yellow]"
            console.print(f"  [{tc.test_case_id}] {tc.test_case_name} ({steps_info})")
    except Exception as e:
        console.print(f"[red]Validation failed: {e}[/red]")
        sys.exit(1)


def _print_summary(summary) -> None:
    """Print execution summary to console using Rich."""
    table = Table(title="Test Execution Summary", show_header=True, header_style="bold blue")
    table.add_column("Metric", style="bold")
    table.add_column("Value")

    table.add_row("Total Test Cases", str(summary.total_test_cases))
    table.add_row("Passed", f"[green]{summary.passed}[/green]")
    table.add_row("Failed", f"[red]{summary.failed}[/red]")
    table.add_row("Skipped", f"[yellow]{summary.skipped}[/yellow]")
    table.add_row("Execution Time", summary.total_execution_time)
    table.add_row("Pass Rate", f"{summary.pass_rate:.1f}%")

    console.print(table)

    if summary.test_results:
        results_table = Table(title="Test Results", show_header=True, header_style="bold")
        results_table.add_column("ID")
        results_table.add_column("Name")
        results_table.add_column("Module")
        results_table.add_column("Status")
        results_table.add_column("Time")
        results_table.add_column("Comments")

        status_colors = {
            TestStatus.PASS: "green",
            TestStatus.FAIL: "red",
            TestStatus.SKIPPED: "yellow",
            TestStatus.ERROR: "red",
        }

        for r in summary.test_results:
            color = status_colors.get(r.status, "white")
            results_table.add_row(
                r.test_case_id,
                r.test_case_name,
                r.module,
                f"[{color}]{r.status.value}[/{color}]",
                f"{r.execution_time_seconds}s",
                r.comments,
            )

        console.print(results_table)


if __name__ == "__main__":
    cli()
