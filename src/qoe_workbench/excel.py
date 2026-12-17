"""Write a self-contained AUD workbook with numeric cells."""

from io import BytesIO

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .report import Report

MONEY = '"$"#,##0.00;[Red]("$"#,##0.00);"-"'
PERCENT = {"gross_margin", "ebitda_margin", "yoy_growth"}


def workbook(report: Report) -> bytes:
    book = Workbook()
    book.remove(book.active)
    sheets = {
        "Summary": pd.DataFrame([report.summary]),
        "Reported P&L monthly": report.monthly.reset_index(),
        "Reported P&L annual": report.annual.rename_axis("year").reset_index(),
        "Adjustments": report.items,
        "EBITDA bridge": report.bridge.reset_index(),
        "Revenue and margin analysis": report.analysis.reset_index(),
        "Flags": pd.DataFrame({"review": report.flags}),
    }
    for title, frame in sheets.items():
        sheet = book.create_sheet(title)
        sheet.freeze_panes = "B2"
        sheet.sheet_view.showGridLines = False
        sheet.append([col.replace("_", " ").title().replace("Ebitda", "EBITDA")
                      .replace("Sde", "SDE").replace("Ltm", "LTM") for col in frame])
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="18384D")
        sheet.row_dimensions[1].height = 24
        for i, column in enumerate(frame, 1):
            width = max([18, len(column) + 5, *frame[column].astype(str).str.len().tolist()])
            sheet.column_dimensions[get_column_letter(i)].width = min(width + 3, 85)
            for j, value in enumerate(frame[column], 2):
                if pd.isna(value):
                    continue
                cell = sheet.cell(j, i, value)
                if isinstance(value, str):
                    cell.data_type = "s"  # Treat uploaded evidence as literal text.
                    cell.alignment = Alignment(wrap_text=True)
                elif column in PERCENT:
                    cell.number_format = "0.00%"
                elif column == "multiple":
                    cell.number_format = '0.0#"×"'
                elif cell.data_type == "n":
                    cell.number_format = MONEY
                if j % 2 == 0:
                    cell.fill = PatternFill("solid", fgColor="EDF6F4")
        sheet.auto_filter.ref = sheet.dimensions
    stream = BytesIO()
    book.save(stream)
    return stream.getvalue()
