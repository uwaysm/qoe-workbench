"""Offline smoke tests for the CLI, workbook and interactive review."""

import subprocess
from io import BytesIO
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from qoe_workbench.excel import workbook
from qoe_workbench.mapping import SAMPLE
from qoe_workbench.report import Report

APP = SAMPLE.parents[1] / "app" / "streamlit_app.py"


def test_workbook(report: Report) -> None:
    report.items.loc[0, "evidence"] = "=1+1"
    book = load_workbook(BytesIO(workbook(report)))
    assert book.sheetnames == ["Summary", "Reported P&L monthly", "Reported P&L annual",
                               "Adjustments", "EBITDA bridge", "Revenue and margin analysis", "Flags"]
    assert all(s.freeze_panes == "B2" and s["A1"].font.bold for s in book)
    assert book["Summary"]["D2"].value == 355660
    assert "Fictional sample" in book["Summary"]["G2"].value
    assert book["EBITDA bridge"].max_row == 25
    assert book["Reported P&L annual"].max_row == 3
    assert "$" in book["EBITDA bridge"]["B2"].number_format
    assert "%" in book["Revenue and margin analysis"]["C2"].number_format
    assert book["Adjustments"]["F2"].value == report.items.iloc[0].rationale
    assert book["Adjustments"]["G2"].data_type == "s"
    assert book["Adjustments"]["G2"].value == "=1+1"
    assert book["Flags"]["A2"].value == report.flags[0]


def test_cli(tmp_path: Path) -> None:
    destination = tmp_path / "report.xlsx"
    tb = subprocess.run(["qoe", "analyse", "--tb", SAMPLE / "trial_balance.csv",
                         "--adjustments", SAMPLE / "adjustments.csv", "--out", destination],
                        capture_output=True, text=True, check=True)
    assert "reported" in tb.stdout and "adjusted" in tb.stdout
    assert "Legal settlement" in tb.stdout and "Flags" in tb.stdout
    assert load_workbook(destination)["Summary"]["D2"].value == 355660
    gl = subprocess.run(["qoe", "analyse", "--gl", SAMPLE / "general_ledger.csv",
                         "--mapping", SAMPLE / "chart_of_accounts_map.yaml", "--multiple", "4.5"],
                        capture_output=True, text=True, check=True)
    assert "None supplied" in gl.stdout and "$1,642,320.00" in gl.stdout


def test_sample_review() -> None:
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert not app.exception and not app.error
    assert [m.value for m in app.metric] == [
        "$364,960.00", "-$9,300.00", "$355,660.00", "$475,660.00", "$1,600,470.00"]
    assert len(app.get("plotly_chart")) == 3
    assert app.get("download_button")
    assert len(app.get("data_editor")[0].value) == 76
    app.radio[0].set_value("General ledger").run()
    assert not app.exception and any("Customer concentration" in w.value for w in app.warning)
    app.number_input[0].set_value(5.).run()
    assert app.metric[-1].value == "$1,778,300.00"
    app.toggle[0].set_value(False).run()
    assert app.metric[-1].value == "—"


def test_upload_review() -> None:
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    app.segmented_control[0].set_value("Upload").run()
    app.file_uploader[0].upload("sample.csv", (SAMPLE / "trial_balance.csv").read_bytes(), "text/csv")
    app.file_uploader[1].upload("map.yaml", (SAMPLE / "chart_of_accounts_map.yaml").read_bytes())
    app.run()
    assert not app.exception and not app.error
    assert app.metric[2].value == "$364,960.00"
    stream = BytesIO()
    pd.read_csv(SAMPLE / "adjustments.csv").to_excel(stream, index=False)
    app.file_uploader[2].upload("adjustments.xlsx", stream.getvalue()).run()
    assert not app.exception and not app.error
    assert app.metric[2].value == "$355,660.00"


def test_edit_adjustments() -> None:
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    editor = app.get("data_editor")[0]
    names = editor.value["name"]
    settlement = int(names[names == "Legal settlement"].index[0])
    holiday = int(names[names == "Private travel"].index[0])
    app.session_state[editor.proto.id] = {
        "edited_rows": {settlement: {"enabled": False}},
        "deleted_rows": [holiday],
        "added_rows": [{"enabled": True, "period": "2025-12", "amount": 540,
                        "name": "Sample expense", "category": "one-off", "direction": "add-back",
                        "rationale": "Fictional sample correction", "evidence": "Sample note"}],
    }
    app.run()
    assert not app.error and not app.exception
    assert app.metric[2].value == "$329,000.00"  # 355,660 - 24,000 - 3,200 + 540
