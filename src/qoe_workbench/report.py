"""Shared report for the command line, workbook and interactive app."""

from dataclasses import dataclass
from math import isfinite

import pandas as pd

from .adjustments import prepare
from .analysis import trends
from .bridge import reconcile
from .flags import screen
from .statements import profit_and_loss


@dataclass
class Report:
    monthly: pd.DataFrame
    annual: pd.DataFrame
    items: pd.DataFrame
    bridge: pd.DataFrame
    analysis: pd.DataFrame
    flags: list[str]
    summary: dict[str, str | float]
    summary_start: str

    @property
    def summary_items(self) -> pd.DataFrame:
        """Keep chart adjustments in the same window as the headline figures."""
        return self.items[self.items.period >= self.summary_start]


def analyse(ledger: pd.DataFrame, rows: pd.DataFrame, multiple: float | None = None) -> Report:
    """Summarise the latest twelve calendar months or shorter available history."""
    monthly = profit_and_loss(ledger)
    items = prepare(rows, monthly.index)
    bridge = reconcile(monthly, items)
    last = pd.Period(monthly.index[-1], freq="M")
    start = max(str(last - 11), monthly.index[0])
    window = bridge.loc[start:]
    summary = {"period": f"{start} – {last}", **window.sum().round(2).to_dict()}
    if "source" in ledger and ledger.source.nunique() == 1:
        summary["source"] = ledger.source.iloc[0]
    flags = screen(ledger, monthly, items)
    if len(window) != last.ordinal - pd.Period(start, freq="M").ordinal + 1:
        flags.append("Missing months in the summary period. Totals cover available months only.")
    if multiple is not None:
        if not isfinite(multiple) or multiple < 0:
            raise ValueError("Use a finite, non-negative multiple.")
        if len(window) == 12:
            summary["multiple"] = multiple
            summary["enterprise_value"] = round(summary["adjusted"] * multiple, 2)
        else:
            flags.append("Enterprise value needs twelve consecutive months of earnings.")
    return Report(monthly, profit_and_loss(ledger, annual=True), items, bridge,
                  trends(monthly), flags, summary, start)


def aud(value: float) -> str:
    return f"{'-' if value < 0 else ''}${abs(value):,.2f}"
