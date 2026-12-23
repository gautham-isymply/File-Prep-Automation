"""Literal-safe Rich output for interactive and redirected commands."""
from contextlib import nullcontext

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from .models import RunReport
from .post_prep import comparison_lines, format_report, issue_detail, report_issues


def console(*, stderr: bool = False) -> Console:
    # Resolve streams on each call so redirection and CLI runners stay supported.
    return Console(highlight=False, markup=False, stderr=stderr)


def message(value: str, style: str = "", *, stderr: bool = False) -> None:
    terminal = console(stderr=stderr)
    terminal.print(Text(value, style=style), soft_wrap=not terminal.is_terminal)


def panel(title: str, value: str) -> None:
    terminal = console()
    if terminal.is_terminal:
        terminal.print(Panel(Text(value), title=Text(title), border_style="cyan"))
    else:
        terminal.print(Text(f"{title}\n{value}"), soft_wrap=True)


def section(title: str) -> None:
    terminal = console()
    if terminal.is_terminal:
        terminal.print(Rule(Text(title, style="bold"), align="left", style="cyan"))
    else:
        terminal.print(Text(title), soft_wrap=True)


def _print_comparisons(terminal: Console, lines: list[str]) -> None:
    for line in lines:
        caution = any(tag in line for tag in ("PROVISIONAL", "UNAVAILABLE"))
        terminal.print(Text(line, style="yellow" if caution else ""),
                       soft_wrap=not terminal.is_terminal)


def show_comparisons(lines: list[str]) -> None:
    if lines:
        section("Combined source comparisons")
        _print_comparisons(console(), lines)


def show_report(report: RunReport, *, concise: bool = False) -> None:
    terminal = console()
    if not terminal.is_terminal:
        terminal.print(Text(format_report(report, concise=concise)), soft_wrap=True)
        return

    status_style = "red" if report.status == "FAILED" else ("yellow" if report.warnings else "green")
    title = Text(f"[{report.status}]", style=f"bold {status_style}")
    title.append(f" {report.profile}", style="bold")
    terminal.print(Rule(title, align="left", style=status_style))

    summary = Table.grid(padding=(0, 2, 0, 0))
    summary.add_column(style="bold cyan")
    summary.add_column(overflow="fold")
    summary.add_row("Source", Text(report.input_path))
    if report.source_sheet:
        summary.add_row("Sheet", Text(report.source_sheet))
    summary.add_row("Rows", Text(f"{report.rows_in:,} input / {report.rows_out:,} result"))
    counts = Text(f"Errors {report.errors:,}", style="red" if report.errors else "")
    counts.append(" / ")
    counts.append(f"Warnings {report.warnings:,}", style="yellow" if report.warnings else "")
    summary.add_row("Quality", counts)
    if report.output_path:
        summary.add_row("Output", Text(report.output_path))
    if report.report_path:
        summary.add_row("Quality report", Text(str(report.report_path)))
    terminal.print(summary)

    issues, notes = report_issues(report, concise)
    if issues or notes:
        terminal.print(Rule(Text("Issues", style="bold"), align="left", style=status_style))
        styles = {"ERROR": "bold red", "WARNING": "bold yellow", "INFO": "cyan"}
        for issue in issues:
            line = Text(f"{issue.severity}: ", style=styles[issue.severity])
            line.append(issue_detail(issue))
            terminal.print(line, overflow="fold")
        for note in notes:
            terminal.print(Text(note, style="dim"))

    comparisons = comparison_lines(report)
    if comparisons:
        terminal.print(Rule(Text("Source comparisons", style="bold"), align="left", style="cyan"))
        _print_comparisons(terminal, comparisons)


def choices_table(label: str, choices: list[tuple[str, str]]) -> None:
    table = Table(title=Text(label), box=None, show_header=False, padding=(0, 1))
    table.add_column(style="cyan", no_wrap=True)
    table.add_column(overflow="fold")
    for index, (_, description) in enumerate(choices, 1):
        table.add_row(f"{index}.", Text(description))
    console().print(table)


def preparing(*, announce: bool = False):
    terminal = console()
    if terminal.is_terminal:
        spinner = "line" if terminal.options.ascii_only else "dots"
        return terminal.status(Text("Preparing and checking quality..."), spinner=spinner)
    if announce:
        message("Preparing...")
    return nullcontext()
