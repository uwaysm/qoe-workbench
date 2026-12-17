"""Transparent diligence screening thresholds."""

import pandas as pd


def screen(ledger: pd.DataFrame, pnl: pd.DataFrame, items: pd.DataFrame) -> list[str]:
    """Screen the selected window, measuring gross adjustments before offsets."""
    flags = []
    unknown = ledger.loc[ledger.category == "unmapped", "account_code"].unique()
    if len(unknown):
        flags.append("Unmapped accounts excluded from earnings: " + ", ".join(sorted(unknown)))
    active = items[items.enabled & items.category.ne("sde")]
    base = abs(pnl.ebitda.sum())
    if active.amount.sum() > base * .2:
        flags.append("Gross adjustments exceed 20% of absolute reported EBITDA.")
    # Compare each one-off to its own year so extra history cannot dilute it.
    annual = pnl.ebitda.groupby(pnl.index.str[:4]).sum().abs()
    for row in active[active.category.eq("one-off")].itertuples():
        if row.amount > annual.get(row.period[:4], 0) * .05:
            flags.append(f"One-off exceeds 5% of absolute reported EBITDA for "
                         f"{row.period[:4]}: {row.name} ({row.period}).")
    names = ledger.get("account_name", pd.Series(dtype=str))
    if active.category.eq("related-party").any() or names.str.contains(
        r"related[- ]party", case=False, na=False
    ).any():
        flags.append("Related-party dealings require market evidence.")
    if pnl.ebitda_margin.max() - pnl.ebitda_margin.min() > .15:
        flags.append("EBITDA margin range exceeds 15 percentage points.")
    total = pnl.revenue.sum()
    if total > 0 and len(pnl) >= 6 and pnl.revenue.max() > total * .2:
        flags.append("Month concentration exceeds 20% of revenue.")
    if total > 0 and "customer" in ledger:
        sales = ledger[ledger.category.eq("revenue") & ledger.customer.str.strip().ne("")]
        for customer, amount in sales.groupby("customer").net.sum().items():
            if amount > total * .3:
                flags.append(f"Customer concentration exceeds 30% of revenue: {customer}.")
    return flags
