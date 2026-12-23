from io import BytesIO, StringIO, TextIOWrapper

from rich.console import Console
from typer.testing import CliRunner

from factoryprep import terminal
from factoryprep.cli import app
from factoryprep.models import RunReport


def test_terminal_result_groups_issues_before_comparisons(monkeypatch, tmp_path):
    stream = StringIO()
    screen = Console(file=stream, force_terminal=True, color_system="standard", no_color=False,
                     width=80)
    monkeypatch.setattr(terminal, "console", lambda: screen)
    report = RunReport("sgp", "attendance [red]Dec[/red].csv", source_sheet="[bold]Sheet[/bold]",
                       report_path=tmp_path / "quality.json")
    for index in range(40):
        report.add("INFO", "NOTE", str(index))
    report.add("WARNING", "CHECK_DATE", "Review this date", 3)
    report.add("ERROR", "INVALID_VALUE", "Fix [link] in the source", 4, "NORM")

    terminal.show_report(report)

    output = stream.getvalue()
    assert "\x1b[" in output
    assert "[FAILED]" in output and "Quality report" in output
    assert "[red]Dec[/red]" in output and "[bold]Sheet[/bold]" in output
    assert "INVALID_VALUE (row 4, NORM): Fix [link] in the source" in output
    assert "CHECK_DATE (row 3): Review this date" in output
    assert output.index("INVALID_VALUE") < output.index("CHECK_DATE") < output.index("INFO:")
    assert output.index("Issues") < output.index("Source comparisons")
    assert "12 further issues in JSON report" in output


def test_redirected_failure_shows_custom_audit_path_without_terminal_formatting(tmp_path):
    source = tmp_path / "sgp [November].csv"
    source.write_text("DATE,NORM,OT,DAYFORCEUC1\n20260314,-8,2,1000\n")
    report = tmp_path / ("custom-" + "a" * 100 + ".json")

    result = CliRunner().invoke(app, ["prepare", "-p", "sgp", "-i", str(source),
                                      "--week-ending", "2026-03-14", "--report", str(report)])

    assert result.exit_code == 2, result.output
    assert f"Quality report: {report}" in result.stdout
    assert "NEGATIVE_VALUE" in result.stdout
    assert "Output:" not in result.stdout
    assert "\x1b" not in result.stdout and "Preparing..." not in result.stdout
    assert '"report_path"' not in report.read_text(encoding="utf-8")


def test_terminal_status_works_with_windows_legacy_encoding(monkeypatch):
    monkeypatch.setenv("TERM", "xterm")
    buffer = BytesIO()
    stream = TextIOWrapper(buffer, encoding="cp1252")
    screen = Console(file=stream, force_terminal=True, color_system=None, legacy_windows=False)
    monkeypatch.setattr(terminal, "console", lambda: screen)

    with terminal.preparing():
        pass
    terminal.show_report(RunReport("sgp", "attendance.csv"))

    output = buffer.getvalue().decode("cp1252")
    assert "Preparing and checking quality" in output
    assert "[FAILED] sgp -" in output
