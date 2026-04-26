"""Report generator for HTML and Excel test execution reports."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.models.test_result import ExecutionSummary, TestResult, TestStatus

logger = logging.getLogger(__name__)

TEMPLATE_DIR = Path(__file__).parent / "templates"


class ReportGenerator:
    """Generates test execution reports in HTML and Excel formats."""

    def generate_html_report(self, summary: ExecutionSummary, output_dir: str) -> str:
        """Generate an HTML test execution report."""
        env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)), autoescape=True)
        template = env.get_template("report_template.html")

        passed_results = [r for r in summary.test_results if r.status == TestStatus.PASS]
        failed_results = [r for r in summary.test_results if r.status == TestStatus.FAIL]
        skipped_results = [r for r in summary.test_results if r.status == TestStatus.SKIPPED]
        error_results = [r for r in summary.test_results if r.status == TestStatus.ERROR]

        html_content = template.render(
            summary=summary,
            passed_results=passed_results,
            failed_results=failed_results,
            skipped_results=skipped_results,
            error_results=error_results,
            generation_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = Path(output_dir) / f"test_report_{timestamp}.html"
        output_path.write_text(html_content)
        return str(output_path)

    def generate_excel_report(self, summary: ExecutionSummary, output_dir: str) -> str:
        """Generate an Excel test execution report."""
        wb = Workbook()
        ws = wb.active
        ws.title = "Test Execution Report"

        # Styles
        header_font = Font(name="Calibri", bold=True, color="FFFFFF", size=12)
        header_fill = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
        section_font = Font(name="Calibri", bold=True, size=11)
        section_fill = PatternFill(start_color="D6E4F0", end_color="D6E4F0", fill_type="solid")
        pass_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
        fail_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
        skip_fill = PatternFill(start_color="FFEB9C", end_color="FFEB9C", fill_type="solid")
        border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )
        center_align = Alignment(horizontal="center", vertical="center")

        row = 1

        # Title
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
        cell = ws.cell(row=row, column=1, value="Test Execution Report")
        cell.font = Font(name="Calibri", bold=True, size=16, color="FFFFFF")
        cell.fill = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
        cell.alignment = center_align
        row += 1

        # Project & Date
        ws.cell(row=row, column=1, value="Project:").font = Font(bold=True)
        ws.cell(row=row, column=2, value=summary.project_name)
        row += 1
        ws.cell(row=row, column=1, value="Execution Date:").font = Font(bold=True)
        ws.cell(row=row, column=2, value=summary.execution_date.strftime("%d %b %Y"))
        row += 2

        # Execution Summary
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
        cell = ws.cell(row=row, column=1, value="Execution Summary")
        cell.font = section_font
        cell.fill = section_fill
        row += 1

        summary_labels = ["Passed", "Failed", "Skipped"]
        summary_values = [summary.passed, summary.failed, summary.skipped]
        summary_fills = [pass_fill, fail_fill, skip_fill]
        for i, (label, value, fill) in enumerate(zip(summary_labels, summary_values, summary_fills)):
            c = ws.cell(row=row, column=1 + i * 2, value=f"{label}: {value}")
            c.font = Font(bold=True)
            c.fill = fill
            c.alignment = center_align
        row += 2

        # Execution Details
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
        cell = ws.cell(row=row, column=1, value="Execution Details")
        cell.font = section_font
        cell.fill = section_fill
        row += 1

        details = [
            ("Total Test Cases", str(summary.total_test_cases)),
            ("Execution Time", summary.total_execution_time),
            ("Environment", summary.environment),
            ("Browser", summary.browser),
            ("Executed By", summary.executed_by),
        ]
        for label, value in details:
            ws.cell(row=row, column=1, value=label).font = Font(bold=True)
            ws.cell(row=row, column=2, value=value)
            row += 1
        row += 1

        # Results table
        row = self._write_results_section(
            ws, row, "All Test Results", summary.test_results,
            header_font, header_fill, border, center_align,
            pass_fill, fail_fill, skip_fill,
        )

        # Column widths
        widths = [15, 40, 18, 12, 18, 45, 15]
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = Path(output_dir) / f"test_report_{timestamp}.xlsx"
        wb.save(str(output_path))
        return str(output_path)

    @staticmethod
    def _write_results_section(
        ws,
        start_row: int,
        title: str,
        results: list[TestResult],
        header_font: Font,
        header_fill: PatternFill,
        border: Border,
        align: Alignment,
        pass_fill: PatternFill,
        fail_fill: PatternFill,
        skip_fill: PatternFill,
    ) -> int:
        """Write a results section to the worksheet."""
        row = start_row

        # Section header
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=7)
        cell = ws.cell(row=row, column=1, value=title)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = align
        row += 1

        # Column headers
        headers = ["Test Case ID", "Test Case Name", "Module", "Status", "Execution Time", "Comments"]
        for col, header in enumerate(headers, 1):
            c = ws.cell(row=row, column=col, value=header)
            c.font = Font(bold=True, size=10)
            c.fill = PatternFill(start_color="B4C6E7", end_color="B4C6E7", fill_type="solid")
            c.border = border
            c.alignment = align
        row += 1

        # Data rows
        status_fills = {
            TestStatus.PASS: pass_fill,
            TestStatus.FAIL: fail_fill,
            TestStatus.SKIPPED: skip_fill,
            TestStatus.ERROR: fail_fill,
        }

        for result in results:
            exec_time = f"{result.execution_time_seconds}s"
            row_data = [
                result.test_case_id,
                result.test_case_name,
                result.module,
                result.status.value,
                exec_time,
                result.comments,
            ]
            for col, value in enumerate(row_data, 1):
                c = ws.cell(row=row, column=col, value=value)
                c.border = border
                if col == 4:
                    c.fill = status_fills.get(result.status, PatternFill())
                    c.font = Font(bold=True)
                c.alignment = align if col != 6 else Alignment(horizontal="left", vertical="center")
            row += 1

        return row + 1
