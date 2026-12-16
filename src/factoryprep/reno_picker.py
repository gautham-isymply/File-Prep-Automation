"""Desktop worksheet choice for Reno Explorer drops."""
from datetime import date
from pathlib import Path

import typer

from .config import load_profile, profiles_directory
from .detect import filename_rule
from .drop_paths import create_drop_folder
from .interactive import CancelRun, ResolvedInput
from .models import RunReport
from .pipelines.reno import RenoHoursSuggestion
from .reno_sheet import RenoSheetOption, recent_reno_sheets
from .safety import file_hash, write_json


def choose_sheet(source_name: str, options: list[RenoSheetOption]) -> RenoSheetOption:
    import tkinter as tk
    from tkinter import ttk

    try:
        window = tk.Tk()
    except tk.TclError as exc:
        raise ValueError(f"Could not open the Reno sheet picker: {exc}") from exc
    selected = tk.IntVar(window, -1)
    result = None

    def confirm():
        nonlocal result
        index = selected.get()
        if 0 <= index < len(options) and not options[index].problem:
            result = options[index]
            window.destroy()

    window.title("FactoryPrep - Choose Reno worksheet")
    window.resizable(False, False)
    content = ttk.Frame(window, padding=20)
    content.grid(sticky="nsew")
    ttk.Label(content, text=source_name, font=("Segoe UI", 11, "bold")).grid(sticky="w")
    ttk.Label(content, text="Choose one of the most recent timecard sheets.").grid(
        sticky="w", pady=(3, 12))
    for index, option in enumerate(options):
        radio = ttk.Radiobutton(content, text=option.name.strip(), variable=selected, value=index,
                                command=lambda: prepare.state(["!disabled"]))
        radio.grid(sticky="w")
        if option.problem:
            radio.state(["disabled"])
            detail = option.problem
        else:
            detail = f"Dates present: {', '.join(map(str, option.dates))}"
            if option.missing:
                detail += f"\nMissing source dates: {', '.join(option.missing)}"
        ttk.Label(content, text=detail, wraplength=480, justify="left").grid(
            padx=(23, 0), pady=(1, 12), sticky="w")

    buttons = ttk.Frame(content)
    buttons.grid(sticky="e", pady=(6, 0))
    ttk.Button(buttons, text="Cancel", command=window.destroy).grid(row=0, column=0, padx=(0, 8))
    prepare = ttk.Button(buttons, text="Prepare", command=confirm)
    prepare.grid(row=0, column=1)
    prepare.state(["disabled"])
    window.bind("<Escape>", lambda _event: window.destroy())
    window.bind("<Return>", lambda _event: confirm())
    window.update_idletasks()
    x = max(0, (window.winfo_screenwidth() - window.winfo_reqwidth()) // 2)
    y = max(0, (window.winfo_screenheight() - window.winfo_reqheight()) // 2)
    window.geometry(f"+{x}+{y}")
    window.attributes("-topmost", True)
    window.after(500, lambda: window.attributes("-topmost", False))
    window.mainloop()
    if result is None:
        raise CancelRun("Reno worksheet selection cancelled")
    return result


def confirm_hours(suggestion: RenoHoursSuggestion) -> bool:
    import tkinter as tk
    from tkinter import messagebox

    try:
        window = tk.Tk()
    except tk.TclError as exc:
        raise ValueError(f"Could not open the Reno hours review: {exc}") from exc
    try:
        window.withdraw()
        window.attributes("-topmost", True)
        return messagebox.askyesno(
            "FactoryPrep - Review Reno hours",
            f"{suggestion.sheet.strip()} | Cell {suggestion.cell}\n"
            f"Source text: {suggestion.text!r}\n\n"
            f"Use {suggestion.hours:g} hours for this preparation?\n\n"
            "Choose No to correct the source workbook manually.",
            parent=window, default=messagebox.NO,
        )
    finally:
        window.destroy()


def resolve_picked_reno(source: Path, profile: str, config_dir: Path | None, sheet: str | None,
                        week_ending: date | None, overrides: Path | None,
                        run_date: date) -> ResolvedInput | None:
    if profile not in {"auto", "reno"} or source.suffix.lower() not in {".xlsx", ".xlsm"}:
        return None
    profile_path = (config_dir or profiles_directory()) / "reno.yaml"
    if not profile_path.is_file() and profile == "auto":
        return None
    profile_sha256 = file_hash(profile_path)
    spec = load_profile("reno", config_dir)
    pattern = spec.get("timecard", {}).get("picker_week_pattern")
    rule = filename_rule(source, spec)
    if not pattern or (profile == "auto" and not rule):
        return None
    try:
        if sheet or week_ending or overrides:
            raise ValueError("The Reno sheet picker chooses the sheet and week. Run a regular drop "
                             "to supply explicit input options.")
        source_sha256 = file_hash(source)
        typer.echo("Reading Reno worksheet headers...")
        options = recent_reno_sheets(source, pattern)
        if not options:
            raise ValueError("No Reno worksheets have names in the YYYY wk NN format")
        if all(option.problem for option in options):
            raise ValueError("; ".join(f"{option.name}: {option.problem}" for option in options))
        choice = choose_sheet(source.name, options)
        if file_hash(source) != source_sha256 or file_hash(profile_path) != profile_sha256:
            raise ValueError("Reno source or profile changed during worksheet selection. Retry the drop.")
    except (ValueError, OSError) as exc:
        folder = create_drop_folder(source, "reno", run_date, "Unscoped")
        report = folder / f"{source.stem}_reno_prepared_quality.json"
        failure = RunReport("reno", str(source))
        failure.add("ERROR", "RENO_PICKER_FAILURE", str(exc))
        write_json(report, failure.as_dict())
        typer.echo(f"Quality report: {report}")
        raise
    return ResolvedInput("reno", choice.name, choice.week, None, spec, {
        "source_sha256": source_sha256, "profile_sha256": profile_sha256,
        "sheets": [choice.name], "week_ending": str(choice.week),
        "origins": {"profile": "cli" if profile == "reno" else "filename",
                    "sheet": "reno_picker", "week_ending": "selected_worksheet"},
        "filename_rules": ["reno"] if rule else [],
    })
