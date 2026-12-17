"""Calendar-aware revenue and profitability trends."""

import pandas as pd


def trends(pnl: pd.DataFrame) -> pd.DataFrame:
    """Leave growth and LTM blank where calendar history is incomplete."""
    result = pnl[["revenue", "gross_margin", "ebitda_margin"]].copy()
    months = pd.period_range(pnl.index.min(), pnl.index.max(), freq="M").astype(str)
    sales = pnl.revenue.reindex(months)
    prior = sales.shift(12).replace(0, float("nan"))
    result["yoy_growth"] = sales / prior - 1
    result["seasonal_average"] = sales.groupby(months.str[5:]).transform("mean")
    result["ltm_revenue"] = sales.rolling(12).sum()
    result["run_rate"] = sales * 12
    result["run_rate_gap"] = result.run_rate - result.ltm_revenue
    return result
