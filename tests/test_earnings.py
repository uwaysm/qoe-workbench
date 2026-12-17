"""Statement, audit trail, valuation and analytical checks."""

import pandas as pd
import pytest

from qoe_workbench.adjustments import prepare
from qoe_workbench.analysis import trends
from qoe_workbench.bridge import waterfall
from qoe_workbench.flags import screen
from qoe_workbench.report import Report, analyse
from qoe_workbench.statements import profit_and_loss


def test_statements(report: Report) -> None:
    jan = report.monthly.loc["2024-01"]
    assert jan.gross_profit == 190000 - 79800
    assert jan.ebitda == 110200 - 43000 - 9500 - 11000
    assert jan.net_profit == jan.ebitda - 2400 + 350 - 4000
    assert jan.gross_margin == .58
    assert report.monthly.loc["2025-06", "non_operating"] == 12500
    assert report.annual.loc["2025", "ebitda"] == 364960
    assert report.annual.loc["2025", "ebitda_margin"] == pytest.approx(364960 / 2032000)


def test_categories_and_evidence(report: Report, ledger: pd.DataFrame) -> None:
    impacts = report.items.groupby("name").impact.sum().to_dict()
    assert impacts == {"Owner salary to market": -4000 * 24, "Premises rent": 2000 * 24,
                       "Working owner salary": 10000 * 24, "Legal settlement": 24000,
                       "Relief grant": -18000, "Private travel": 3200, "Insurance payout": -12500}
    for item in report.items.itertuples():
        entry = ledger.iloc[int(item.evidence.split()[-1]) - 2]
        assert entry.period == item.period
        if item.category in ("one-off", "personal", "non-operating"):
            assert item.impact == -entry.net


def test_bridge_and_valuation(report: Report) -> None:
    b = report.bridge
    assert (b.reported + b.adjustments == b.adjusted).all()
    assert (b.adjusted + 10000 == b.sde).all()
    assert b.loc["2025-03", "adjustments"] == 22000
    assert report.summary["adjusted"] == 355660
    assert report.summary["enterprise_value"] == 355660 * 4.5
    recent = waterfall(report.summary["reported"], report.summary_items).data[0]
    assert recent.y[-1] == 355660
    chart = waterfall(b.reported.sum(), report.items).data[0]
    assert chart.measure[0] == "absolute" and chart.measure[-1] == "total"
    assert sum(chart.y[:-1]) == chart.y[-1] == b.adjusted.sum()


def test_exclude_and_reverse(ledger: pd.DataFrame, rows: pd.DataFrame) -> None:
    rows["enabled"] = True
    rows.loc[0, "enabled"] = False
    rows.loc[2, "direction"] = "deduction"
    report = analyse(ledger, rows)
    assert report.items.loc[0, "impact"] == 0
    assert report.items.loc[0, "evidence"] == rows.loc[0, "evidence"]
    assert report.bridge.iloc[0].adjustments == -2000
    assert "enterprise_value" not in report.summary


@pytest.mark.parametrize(("field", "value"), [
    ("period", "2026-01"), ("amount", "-5"), ("direction", "minus"),
    ("rationale", " "), ("evidence", ""), ("enabled", "maybe"),
])
def test_audit_validation(rows: pd.DataFrame, field: str, value: str) -> None:
    months = pd.Index(rows.period.unique())
    rows[field] = value
    with pytest.raises(ValueError):
        prepare(rows, months)


def test_trends(report: Report) -> None:
    data = report.analysis
    assert data.yoy_growth.iloc[:12].isna().all()
    assert data.yoy_growth.iloc[12] == pytest.approx(9600 / 190000)
    assert data.seasonal_average.iloc[0] == 194800
    assert data.ltm_revenue.iloc[:11].isna().all()
    assert data.ltm_revenue.iloc[-1] == 2032000
    assert data.run_rate.iloc[-1] == (184000 + 23 * 800) * 12
    assert data.run_rate_gap.iloc[-1] == data.run_rate.iloc[-1] - 2032000


def test_gaps_and_zero_sales(ledger: pd.DataFrame, rows: pd.DataFrame) -> None:
    ledger = ledger[ledger.period.ne("2025-10")].copy()
    ledger.loc[ledger.period.eq("2024-01"), "net"] = 0
    pnl = profit_and_loss(ledger)
    assert pd.isna(pnl.gross_margin.iloc[0])
    assert pd.isna(trends(pnl).yoy_growth.iloc[12])
    report = analyse(ledger, rows.iloc[:0], 4)
    assert pd.isna(report.analysis.ltm_revenue.iloc[-1])
    assert "enterprise_value" not in report.summary
    assert any("Missing months" in flag for flag in report.flags)
    with pytest.raises(ValueError, match="multiple"):
        analyse(ledger, rows.iloc[:0], -1)


def test_flags(report: Report, ledger: pd.DataFrame) -> None:
    assert any("Legal settlement" in flag for flag in report.flags)
    assert not any("Insurance payout" in flag for flag in report.flags)
    for keyword in ["Customer concentration", "Gross adjustments", "Related-party", "margin range"]:
        assert any(keyword in flag for flag in report.flags)
    pnl = report.monthly.iloc[:6].copy()
    pnl["revenue"] = [1000, 100, 100, 100, 100, 100]
    pnl["ebitda"] = 1000
    ledger.loc[0, "category"] = "unmapped"
    flags = screen(ledger, pnl, report.items)
    for keyword in ["Month concentration", "One-off", "Unmapped accounts excluded from earnings: 4000"]:
        assert any(keyword in flag for flag in flags)
    assert not screen(ledger.iloc[:0], pnl.assign(ebitda_margin=.2, revenue=100),
                      report.items.iloc[:0])
