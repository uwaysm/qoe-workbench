"""Import and chart of accounts checks."""

from io import BytesIO

import pandas as pd
import pytest

from qoe_workbench.ingest import cents, load_ledger
from qoe_workbench.mapping import SAMPLE, map_accounts
from qoe_workbench.report import Report, analyse


def csv(text: str) -> BytesIO:
    stream = BytesIO(text.encode())
    stream.name = "sample.csv"
    return stream


def test_sources_reconcile(report: Report, rows: pd.DataFrame) -> None:
    tb = load_ledger(SAMPLE / "trial_balance.csv", "tb")
    assert len(tb.period.unique()) == 24
    mapped = map_accounts(tb, SAMPLE / "chart_of_accounts_map.yaml")
    assert "unmapped" not in mapped.category.values
    other = analyse(mapped, rows)
    pd.testing.assert_frame_equal(report.monthly, other.monthly)
    pd.testing.assert_frame_equal(report.bridge, other.bridge)


@pytest.mark.parametrize("kind", ["tb", "gl"])
def test_xlsx_codes_and_blank_sides(kind: str) -> None:
    data = pd.DataFrame({"account_code": ["001", "02", "03"], "debit": [0.1, 0.2, ""],
                         "credit": ["", "", 0.3], "period": "2025-02",
                         "date": pd.Timestamp("2025-02-03")})
    file = BytesIO()
    file.name = "sample.xlsx"
    data.to_excel(file, index=False)
    ledger = load_ledger(file, kind)
    assert ledger.net.tolist() == [-.1, -.2, .3]
    assert ledger.period.unique().tolist() == ["2025-02"]
    mapped = map_accounts(ledger, BytesIO(b"001: wages"))
    assert mapped.category.tolist() == ["wages", "unmapped", "unmapped"]


@pytest.mark.parametrize("value", ["-1", "1.001", "bad", "inf", "nan"])
def test_invalid_amount(value: str) -> None:
    with pytest.raises(ValueError, match="AUD"):
        cents(value)


@pytest.mark.parametrize(("text", "error"), [
    ("period,account_code,debit,credit\n2025-01,1,1,0\n2025-02,2,0,1", "balance"),
    ("period,account_code,debit,credit\n2025-1,1,0,0", "YYYY"),
    ("period,account_code,debit,credit\n2025-01,,0,0", "account code"),
    ("period,account_code\n2025-01,1", "Missing"),
    ("period,account_code\n", "empty"),
])
def test_bad_tb(text: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        load_ledger(csv(text), "tb")


@pytest.mark.parametrize("date", ["", "2025-02", "2025-02-29", "31/01/2025"])
def test_bad_gl_date(date: str) -> None:
    with pytest.raises(ValueError):
        load_ledger(csv(f"date,account_code,debit,credit\n{date},1,0,0"), "gl")


@pytest.mark.parametrize("content", [b"{}", b"4000: sales", b"[", b"4000"])
def test_invalid_mapping(ledger: pd.DataFrame, content: bytes) -> None:
    with pytest.raises(ValueError):
        map_accounts(ledger, BytesIO(content))
