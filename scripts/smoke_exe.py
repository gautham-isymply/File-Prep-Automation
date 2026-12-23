"""Smoke a copied standalone EXE outside the checkout using synthetic inputs only."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import PatternFill


def smoke(executable: Path) -> None:
    with tempfile.TemporaryDirectory(prefix="factoryprep-smoke-") as temporary:
        root = Path(temporary)
        binary = root / "factoryprep.exe"
        shutil.copy2(executable, binary)
        env = {key: value for key, value in os.environ.items()
               if key not in {"PYTHONPATH", "PYTHONHOME"}}

        def command(*args: str, expected: int = 0, input_text: str | None = None) -> str:
            result = subprocess.run(
                [str(binary), *args], check=False, cwd=root, env=env, capture_output=True,
                text=True, encoding="utf-8", errors="replace", timeout=60,
                input=input_text,
            )
            if result.returncode != expected:
                raise AssertionError(f"{args}: exit {result.returncode}\n"
                                     f"{result.stdout}\n{result.stderr}")
            return result.stdout + result.stderr

        assert "prepare" in command("--help")
        assert "drop" in command()
        profiles = ("sgp", "gbr", "ccb", "cbg_core", "cbg_starline", "jz",
                    "dayforce_ccb", "dayforce_non_ccb", "reno", "taiwan", "fagl", "farmingdale",
                    "ana", "zpe_orders", "zpe_revenue")
        listed = command("profiles")
        for profile in profiles:
            assert profile in listed
            assert f"id: {profile}" in command("describe", profile)
        sources = [root / "first input.csv", root / "second input.csv"]
        for source in sources:
            source.write_text("DATE,NORM,OT,DAYFORCEUC1\n20260314,8,2,1000\n", encoding="utf-8")
        original = [source.read_bytes() for source in sources]
        assert "PREPARED" in command("prepare", "--profile", "sgp", "--input",
                                     str(sources[0]), "--strict", "--week-ending", "2026-03-14")
        for _ in range(2):
            log = command(*map(str, sources), "--week-ending", "2026-03-14")
            assert "2 succeeded; 0 failed" in log
            assert log.count("Paid hours (ZPAIDHRS) = 8.0 | OT hours (ZOTHRS) = 2.0") == 2
        weekly = list(root.glob("factoryprep/sgp/*_WE-2026-03-14_*/*_quality.json"))
        assert len(weekly) == len({audit.parent for audit in weekly}) == 4
        assert "0 succeeded; 1 failed; later files/jobs not processed" in command(
            "drop", str(root / "missing.csv"), str(sources[0]), "--week-ending", "2026-03-14", expected=2,
        )
        bad = root / "bad.csv"
        bad.write_text("DATE,NORM,OT\n20260314,-8,2\n", encoding="utf-8")
        assert "FAILED" in command(str(bad), "--week-ending", "2026-03-14", expected=2)
        assert "FAILED" in command("validate", "--profile", "sgp", "--input",
                                   str(bad), expected=2)
        assert [source.read_bytes() for source in sources] == original
        legacy = root / "sgp_legacy.xls"
        shutil.copy2(Path(__file__).resolve().parents[1] / "tests/fixtures/synthetic_sgp.xls", legacy)
        legacy_before = legacy.read_bytes()
        assert "PREPARED" in command(str(legacy), input_text="")
        assert legacy.read_bytes() == legacy_before
        reports = [json.loads(p.read_text()) for p in root.glob("factoryprep/*/*/*_quality.json")]
        assert {r["status"] for r in reports} == {"PREPARED", "FAILED"}

        guided = root / "Attendance 8 - 14 Mar 2026.csv"
        guided.write_bytes(sources[0].read_bytes())
        assert "Please try again" in command(str(guided), "--interactive",
                                              input_text="2026-03-15\n2026-03-14\n")
        assert "PREPARED" in command(str(guided), "--no-interactive", input_text="")
        assert "Drop cancelled" in command(str(guided), "--interactive", expected=2, input_text="")
        assert "Drop cancelled" in command(str(guided), "--interactive", expected=2, input_text="cancel\n")
        assert "1 succeeded; 0 failed; 1 skipped" in command(
            str(guided), str(sources[1]), "--interactive", input_text="skip\n2026-03-14\n", expected=2)

        gbr = root / "ambiguous-gbr.csv"
        gbr.write_text("DATEIN,DATEOUT,REGHOURS,O1HOURS,O2HOURS\n14/03/2026,14/03/2026,0.5,0,0\n")
        assert "AMBIGUOUS_TIME_FRACTION" in command("prepare", "--profile", "gbr", "--input", str(gbr), expected=2)
        reno = root / "reno.csv"
        with reno.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["Name", *[f"{day:02d}/03/2026" for day in range(8, 15)]])
            writer.writerow(["Synthetic employee", 0, "8,75", "8,75", "8,75", "8,75", "8,75", 0])
        assert "PREPARED" in command("prepare", "--profile", "reno", "--input", str(reno),
                                    "--week-ending", "2026-03-14", "--strict")
        assert json.loads((root / "reno_reno_prepared_quality.json").read_text())["diagnostics"]["weekly_paid_hours"] == 43.75
        weekdays = root / "reno weekdays.csv"
        weekdays.write_text("Name,09/03/2026,10/03/2026,11/03/2026,12/03/2026,13/03/2026\n"
                            "Synthetic,8,8,8,8,8\n", encoding="utf-8")
        log = command("drop", str(weekdays), input_text="")
        assert "PREPARED" in log
        assert "Paid Hours for Sunday 2026-03-08 was set to 0" in log
        assert "Paid Hours for Saturday 2026-03-14 was set to 0" in log
        components = []
        for profile, code, location in [("dayforce_ccb", "1000 > Direct Labor", "DPC CCB"),
                                        ("dayforce_non_ccb", "1025 > Plugs", "DPC BUS")]:
            source = root / f"{profile}.csv"
            source.write_text("Cost_Center,Pay_Date,Location,Pay_Category,Normal\n"
                              f"{code},03/14/2026,{location},Reg,8\n"
                              f"{code},03/14/2026,{location},OT 1.5,2\n", encoding="utf-8")
            assert profile in command("detect", "--input", str(source))
            assert "EXTERNAL_REFRESH_NOT_PERFORMED" in command("validate", "--profile", profile,
                                                                 "--input", str(source), expected=2)
            attestation = root / f"{profile}-evidence.yaml"
            attestation.write_text(json.dumps({"source_evidence": {
                "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                "refreshed_at": "2026-03-15T09:00:00-05:00", "approved_by": "synthetic smoke",
            }}), encoding="utf-8")
            audit = root / f"{profile}-audit.json"
            assert "PREPARED" in command("prepare", "--profile", profile, "--input", str(source),
                                        "--week-ending", "2026-03-14", "--overrides", str(attestation),
                                        "--strict", "--report", str(audit))
            components.append(audit)
        combined = root / "combined.json"
        assert "RECONCILED" in command("reconcile", "--group", "us", "--component", str(components[0]),
                                     "--component", str(components[1]), "--output", str(combined))
        assert json.loads(combined.read_text())["paid_hours"] == 16

        jz = root / "Labor In Plant Support 2026 WK 8.xlsx"
        wb = Workbook()
        sh = wb.active
        sh.title = "Markup Calc - Payroll In 2026"
        sh["A6"], sh["A7"], sh["I7"] = "Invoiced 2026", "week hrs", 8
        categories = ["Starline", "Cables", "Fibra", "Connectors", "Servertech"]
        for name, row in zip(categories, [9, 13, 17, 21, 25]):
            sh.cell(row, 1, f"Direct Hours ({name})")
            sh.cell(row + 1, 1, "OT")
            sh.cell(row, 9, 100)
            sh.cell(row + 1, 9, 2)
        wb.save(jz)
        wb.close()
        assert "jz" in command("detect", "--input", str(jz))
        assert "PREPARED" in command(str(jz), "--interactive", "--allow-warnings",
                                      input_text="2026-02-28\n")
        jz_report = next(root.glob("factoryprep/jz/*/*_jz_prepared_quality.json"))
        assert json.loads(jz_report.read_text())["diagnostics"]["paid_total"] == 500

        import yaml

        orders = root / "ZPE Orders.xlsx"
        orders_headers = yaml.safe_load(command("describe", "zpe_orders"))["source_headers"]
        wb = Workbook()
        wb.active.title = "DPC DSR Orders YTD"
        wb.active.append(orders_headers)
        order = {
            "Sales Document": "000100", "Sales document item": "000010",
            "Order Input Date": date(2026, 12, 16), "SO Type": "External revenue",
            "Profit Center": "Products", "Line Of Business": "Hyperscale", "Company Code": "ZPE USA",
            "ZRegion": "NAR", "Sales Group": "US Ent.", " Order Qty ": 2, "Unit price": 3,
            "Gross value": 6,
        }
        wb.active.append([order.get(column) for column in orders_headers])
        wb.save(orders)
        wb.close()
        orders_before = orders.read_bytes()
        assert "1 succeeded; 0 failed" in command(str(orders), input_text="")
        orders_output, = (root / "factoryprep/zpe_orders").rglob("*_zpe_orders_prepared.xlsx")
        wb = load_workbook(orders_output, read_only=True)
        assert wb["YTD"]["AF2"].value == "External Revenue"
        wb.close()
        assert orders.read_bytes() == orders_before

        revenue = root / "ZPE Revenue.xlsx"
        revenue_output = root / "ZPE Revenue Load.csv"
        revenue_headers = yaml.safe_load(command("describe", "zpe_revenue"))["source_headers"]
        wb = Workbook()
        wb.active.append(revenue_headers)
        revenue_detail = {
            "Billing Document": "MTD CM back out", "Sales Document": "MTD CM back out",
            "Billing Doc Date": date(2026, 12, 15), "Profit Center": "Deferred Revenue",
            "Company": "ZPE USA", "Line of Business": "Deferred Revenue",
            "Sales Order Type": "External Revenue", "ZBURegion/Territory": "NAR",
            "Sales Group": "Def. Rev.", "Sale Quantity": 2,
            "Gross Revenue": -1.234565, "Net Revenue": 0,
        }
        wb.active.append([revenue_detail.get(header) for header in revenue_headers])
        revenue_detail["Billing Doc Date"] = date(2026, 11, 30)
        wb.active.append([revenue_detail.get(header) for header in revenue_headers])
        wb.save(revenue)
        wb.close()
        revenue_before = revenue.read_bytes()
        assert "zpe_revenue" in command("detect", "-i", str(revenue))
        assert "VALIDATED" in command("validate", "-p", "zpe_revenue", "-i", str(revenue),
                                      "--month", "202612", "--output", str(revenue_output))
        assert not revenue_output.exists()
        assert "PREPARED" in command("prepare", "-p", "auto", "-i", str(revenue),
                                     "--month", "202612", "-o", str(revenue_output))
        with revenue_output.open(encoding="utf-8-sig", newline="") as stream:
            row, = csv.DictReader(stream)
        assert row["Sales Document"] == "MTD Def. Rev. CM 2026.12"
        assert row["Billing Doc Date"] == "20261215" and row["Segment"] == "ZPE"
        assert row["Gross Revenue"] == "-1.23457" and row["Net Revenue"] == "0.00000"
        assert revenue.read_bytes() == revenue_before

        ccb = root / "ccb.xlsx"
        wb = Workbook()
        wb.active.title = "FTE"
        wb.active.append(["Row Labels", "Dept", "Sum of Reg Hr", "Sum of OT1.5 Hr",
                          "Sum of OT2 Hr", "Sum of Total Hr", "Plant"])
        wb.active.append(["01/07/2026", "3600171000", 65.75, 0, 0, 75.75, "3617"])
        wb.save(ccb)
        wb.close()
        original_ccb = ccb.read_bytes()
        corrections = root / "approved corrections.yaml"
        corrections.write_text(yaml.safe_dump({"corrections": [{
            "profile": "ccb", "match": {"Row Labels": "2026-01-07", "Plant": "3617",
                                         "Dept": "3600171000"},
            "column": "Sum of Reg Hr", "expected_old": 65.75, "new_value": 75.75,
        }]}), encoding="utf-8")
        assert "APPROVED_CORRECTION" in command(
            "prepare", "--profile", "ccb", "--input", str(ccb), "--interactive",
            input_text=f'2026-01-10\n"{corrections}"\n')
        wb = load_workbook(root / "ccb_ccb_prepared.xlsx", read_only=True)
        assert wb.active["C2"].value == 75.75
        wb.close()
        assert "1 succeeded" in command(str(ccb), "--interactive",
                                         input_text=f'2026-01-10\n"{corrections}"\n')
        assert ccb.read_bytes() == original_ccb
        config = root / "reviewed profiles"
        config.mkdir()
        ccb_spec = yaml.safe_load(command("describe", "ccb"))
        ccb_spec["source_sheet"] = "Temp"
        (config / "ccb.yaml").write_text(yaml.safe_dump(ccb_spec), encoding="utf-8")
        wb = load_workbook(ccb)
        wb.copy_worksheet(wb.active).title = "Temp"
        wb.save(ccb)
        wb.close()
        configured = command("prepare", "--profile", "ccb", "--input", str(ccb),
                             "--config-dir", str(config), "--interactive", "--overwrite",
                             input_text=f'2026-01-10\n"{corrections}"\n')
        assert "Choose worksheet" not in configured
        audit = json.loads((root / "ccb_ccb_prepared_quality.json").read_text())
        assert audit["source_sheet"] == "Temp"
        assert audit["diagnostics"]["input_resolution"]["origins"]["sheet"] == "config"

        # Bare EXE drop: bundled CCB scope, inferred period and packaged corrections,
        # with EOF on stdin and no adjacent repository/config/asset directories.
        auto_ccb = root / "2026 DSR Time Data v2.xlsx"
        wb = load_workbook(ccb)
        wb["FTE"].title = "CCB 2026 FTE Data"
        wb["Temp"].title = "CCB 2026 Temp Data"
        wb.save(auto_ccb)
        wb.close()
        original_auto = auto_ccb.read_bytes()
        auto_log = command(str(auto_ccb), input_text="")
        assert "APPROVED_CORRECTION" in auto_log
        assert "Choose worksheet" not in auto_log and "Path to" not in auto_log
        auto_report = next(root.glob("factoryprep/ccb/*/*v2_ccb_prepared_quality.json"))
        audit = json.loads(auto_report.read_text())
        assert audit["source_sheet"] == "CCB 2026 Temp Data"
        assert audit["diagnostics"]["input_resolution"]["week_ending"] == "2026-01-10"
        assert audit["diagnostics"]["input_resolution"]["origins"]["overrides"] == "config_asset"
        assert auto_ccb.read_bytes() == original_auto

        fagl_spec = yaml.safe_load(command("describe", "fagl"))
        entries = []
        for code, currency in [("3600", "USD"), ("5600", "EUR"), ("7600", "TWD")]:
            source = root / f"{code}.xlsx"
            wb = Workbook()
            sh = wb.active
            sh.title = "Raw"
            sh.append(fagl_spec["source_headers"])
            sh.append(["0131000", "0001", code + "01", "03000", "", "001-ABC", "",
                       "10", currency, 1.235, 1.235, 0, 0, 0, "", "PDU", "PAC"])
            for account, color in [("0131000", "FFFF99"), ("", "FFFF00")]:
                sh.append([account, "", "", "", "", "", "", "", currency,
                           1.235, 1.235, 0, 0, 0, "", "", ""])
                sh.cell(sh.max_row, 1).fill = PatternFill("solid", fgColor=color)
            wb.save(source)
            wb.close()
            entries.append({"company": code, "input": source.name, "sheet": "Raw"})
        manifest = root / "fagl-run.yaml"
        manifest.write_text(json.dumps({"sources": entries}), encoding="utf-8")
        output = root / "FAGL_MM_RECON.xlsx"
        before = {e["input"]: hashlib.sha256((root / e["input"]).read_bytes()).hexdigest() for e in entries}
        assert "PREPARED" in command("prepare-fagl", "--manifest", str(manifest),
                                     "--year-month", "202611", "--output", str(output))
        wb = load_workbook(output, read_only=True)
        assert wb.sheetnames == ["3600", "5600", "7600"]
        assert all(sh["H2"].value == 1.235 and sh["H2"].number_format == "0.00" for sh in wb)
        wb.close()
        assert before == {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in before}

        # Monthly drop uses one-time profile month/sheet settings and groups siblings.
        fagl_profiles = root / "monthly profiles"
        fagl_profiles.mkdir()
        fagl_spec["automation"]["source_sheet"] = "Raw"
        fagl_spec["automation"]["year_month"] = "202611"
        (fagl_profiles / "fagl.yaml").write_text(yaml.safe_dump(fagl_spec), encoding="utf-8")
        assert "1 succeeded" in command(str(root / "3600.xlsx"), str(root / "5600.xlsx"),
                                         str(root / "7600.xlsx"), "--config-dir", str(fagl_profiles),
                                         input_text="")
        assert len(list(root.glob("factoryprep/fagl/*_Month-2026-11_*/FAGL_MM_RECON.xlsx"))) == 1

        # Adjacent config is ignored by default; overrides require explicit CLI opt-in.
        descriptions = {profile: command("describe", profile) for profile in profiles}
        external = root / "config/profiles"
        external.mkdir(parents=True)
        for profile in profiles:
            (external / f"{profile}.yaml").write_text(descriptions[profile], encoding="utf-8")
        external_ccb = yaml.safe_load((external / "ccb.yaml").read_text())
        external_ccb["automation"]["sheet_pattern"] = "Portable Temp"
        (external / "ccb.yaml").write_text(yaml.safe_dump(external_ccb), encoding="utf-8")
        shutil.copy2(corrections, external.parent / "approved_corrections.yaml")
        embedded_log = command(str(auto_ccb), input_text="")
        assert "CCB 2026 Temp Data" in embedded_log and "APPROVED_CORRECTION" in embedded_log
        wb = load_workbook(auto_ccb)
        wb["CCB 2026 Temp Data"].title = "Portable Temp"
        wb.save(auto_ccb)
        wb.close()
        assert "sheet_pattern" in command(str(auto_ccb), input_text="", expected=2)
        external_log = command(str(auto_ccb), "--config-dir", str(external), input_text="")
        assert "Portable Temp" in external_log and "APPROVED_CORRECTION" in external_log

        # Farmingdale: bare EXE drop, Profit Center removal, positional duplicates, and 2xx typo gate.
        farm_headers = [
            "Sales Order", "Doc Date", "Goods Issue Date", "Description",
            "Status", "Description", "Profit Center", "Original Promise Date",
            "STATUS", "New Target Ship Date",
        ]
        farm_clean = root / "FAR-DailyOpenOrders (65).csv"
        with farm_clean.open("w", newline="", encoding="cp1252") as stream:
            writer = csv.writer(stream)
            writer.writerow(farm_headers)
            writer.writerow(["245905", "08/07/26", "12/01/26", "FIRST \u2013 DESC",
                             "A", "SECOND DESC", "CAB", "12/31/27", "RTS", ""])
        farm_before = farm_clean.read_bytes()
        assert b"\x96" in farm_before
        farm_log = command(str(farm_clean), input_text="")
        assert "PREPARED" in farm_log and "1 succeeded" in farm_log
        farm_out = next(root.glob("factoryprep/farmingdale/*_Unscoped_*/*_farmingdale_prepared.csv"))
        with farm_out.open("r", encoding="utf-8-sig", newline="") as stream:
            farm_rows = list(csv.reader(stream))
        assert farm_rows[0] == [
            "Sales Order", "Doc Date", "Goods Issue Date", "Description",
            "Status", "Description", "Original Promise Date", "STATUS", "New Target Ship Date",
        ]
        assert farm_rows[1] == ["245905", "08/07/2026", "12/01/2026", "FIRST \u2013 DESC",
                                "A", "SECOND DESC", "12/31/2027", "RTS", ""]
        assert farm_clean.read_bytes() == farm_before

        farm_typo = root / "farmingdale_typo.csv"
        with farm_typo.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(farm_headers)
            writer.writerow(["263833", "5/7/226", "12/04/26", "D1",
                             "B", "D2", "CON", "5/13/226", "ON TRACK", "12/03/26"])
        assert "DATE_TYPO_CORRECTED" in command(str(farm_typo), expected=2, input_text="")
        assert "PREPARED" in command(str(farm_typo), "--allow-warnings", input_text="")
        # ANA: bare EXE drop, Profit Center removal, Notes exact placeholder cleanup, blank optional dates, and 2xx typo gate.
        ana_headers = [
            "ID", "Sales Document", "Description", "Created On", "Goods Issue Date",
            "Commit Date", "Notes", "Updated Date", "Original Updated Date",
            "Description", "Profit Center",
        ]
        ana_clean = root / "ANA-DailyOpenOrders_(7).csv"
        with ana_clean.open("w", newline="", encoding="cp1252") as stream:
            writer = csv.writer(stream)
            writer.writerow(ana_headers)
            writer.writerow(["1001_10", "1001", "FIRST \u2013 DESC", "3/14/26", "4/1/26",
                             "", "***", "", "", "SECOND DESC", "CAB"])
            writer.writerow(["1002_10", "1002", "THIRD DESC", "3/15/26", "4/2/26",
                             "4/6/26", "****MOVE INTO FEB****", "3/20/26", "3/18/26", "FOURTH DESC", "CAB"])
        ana_before = ana_clean.read_bytes()
        assert b"\x96" in ana_before
        ana_log = command(str(ana_clean), input_text="")
        assert "PREPARED" in ana_log and "1 succeeded" in ana_log
        ana_out = next(root.glob("factoryprep/ana/*_Unscoped_*/*_ana_prepared.csv"))
        with ana_out.open("r", encoding="utf-8-sig", newline="") as stream:
            ana_rows = list(csv.reader(stream))
        assert ana_rows[0] == [
            "ID", "Sales Document", "Description", "Created On", "Goods Issue Date",
            "Commit Date", "Notes", "Updated Date", "Original Updated Date", "Description",
        ]
        assert ana_rows[1] == ["1001_10", "1001", "FIRST \u2013 DESC", "03/14/2026", "04/01/2026",
                               "", "", "", "", "SECOND DESC"]
        assert ana_rows[2] == ["1002_10", "1002", "THIRD DESC", "03/15/2026", "04/02/2026",
                               "04/06/2026", "****MOVE INTO FEB****", "03/20/2026", "03/18/2026", "FOURTH DESC"]
        assert ana_clean.read_bytes() == ana_before

        ana_typo = root / "ana_typo.csv"
        with ana_typo.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(ana_headers)
            writer.writerow(["1003_10", "1003", "D1", "3/14/26", "4/1/26",
                             "5/13/226", " ...", "3/20/26", "5/7/226", "D2", "CON"])
        assert "DATE_TYPO_CORRECTED" in command(str(ana_typo), expected=2, input_text="")
        assert "PREPARED" in command(str(ana_typo), "--allow-warnings", input_text="")
        print(f"PASS standalone EXE: help, {len(profiles)} embedded profiles, prepare, validate, repeated "
              "multi-file bare paths, mixed failures, JSON reports, source preservation, "
              "interactive retry/cancel/EOF/skip, noninteractive no-hang, filename detection, "
              "GBR ambiguity gate, Reno DMY/comma hours, Dayforce evidence and combined US audit, "
              "CCB embedded corrections, ignored adjacent config, explicit config opt-in, JZ weekly matrix, "
              "FAGL command/automatic drops, Farmingdale positional CSV/typo gate, "
              "ZPE Orders spelling, ZPE Revenue monthly CSV, native XLS and fail-fast ordering")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    smoke(parser.parse_args().executable.resolve())
