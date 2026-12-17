"""Credit-positive statements. Expenses appear as negative contributions."""

import pandas as pd

from .mapping import CATEGORIES


def profit_and_loss(ledger: pd.DataFrame, annual: bool = False) -> pd.DataFrame:
    """Compute margins from totals, including for partial calendar years."""
    key = ledger.period.str[:4] if annual else ledger.period
    pnl = ledger.groupby([key, "category"]).net.sum().unstack(fill_value=0)
    pnl = pnl.reindex(columns=CATEGORIES, fill_value=0).drop(columns="balance_sheet").round(2)
    pnl["gross_profit"] = pnl.revenue + pnl.cogs
    pnl["ebitda"] = pnl.gross_profit + pnl.wages + pnl.rent + pnl.other_opex + pnl.non_operating
    pnl["net_profit"] = pnl.ebitda + pnl.da + pnl.interest + pnl.tax
    revenue = pnl.revenue.replace(0, float("nan"))
    pnl["gross_margin"] = pnl.gross_profit / revenue
    pnl["ebitda_margin"] = pnl.ebitda / revenue
    return pnl
