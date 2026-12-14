"""Literal-safe terminal presentation shared by guided preparation adapters."""
from contextlib import nullcontext

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


def console() -> Console:
    # Resolve streams on each call so redirection and CLI runners stay supported.
    return Console(highlight=False, markup=False)


def message(value: str, style: str = "") -> None:
    console().print(Text(value, style=style), soft_wrap=True)


def panel(title: str, value: str) -> None:
    console().print(Panel(Text(value), title=Text(title), border_style="cyan"))


def choices_table(label: str, choices: list[tuple[str, str]]) -> None:
    table = Table(title=Text(label), box=None, show_header=False, padding=(0, 1))
    table.add_column(style="cyan", no_wrap=True)
    table.add_column(overflow="fold")
    for index, (_, description) in enumerate(choices, 1):
        table.add_row(f"{index}.", Text(description))
    console().print(table)


def preparing(enabled: bool):
    terminal = console()
    if enabled and terminal.is_terminal:
        return terminal.status(Text("Preparing and checking quality..."), spinner="dots")
    message("Preparing...")
    return nullcontext()
