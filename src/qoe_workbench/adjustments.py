"""Validate and sign the audit trail without losing excluded entries."""

import pandas as pd

from .ingest import cents, periods, require

FIELDS = ["name", "category", "period", "amount", "direction", "rationale", "evidence"]
DIRECTIONS = {"add-back": 1, "deduction": -1}


def prepare(rows: pd.DataFrame, months: pd.Index) -> pd.DataFrame:
    require(rows, FIELDS)
    items = rows.copy()
    for field in FIELDS:
        items[field] = items[field].fillna("").astype(str).str.strip()
        if items[field].eq("").any():
            raise ValueError(f"Every adjustment needs a value for {field}.")
    items["period"] = periods(items.period)
    if not items.period.isin(months).all():
        raise ValueError("Adjustment period outside the ledger.")
    items["amount"] = items.amount.map(cents).astype(float) / 100
    items["category"] = items.category.str.lower()
    if not items.direction.isin(DIRECTIONS).all():
        raise ValueError("Direction must be add-back or deduction.")
    if "enabled" not in items:
        items["enabled"] = True
    enabled = items.enabled.astype(str).str.lower().map({"true": True, "false": False})
    if enabled.isna().any():
        raise ValueError("Enabled must be true or false.")
    items["enabled"] = enabled.astype(bool)
    sign = items.direction.map(DIRECTIONS).astype(float)
    items["impact"] = items.amount * sign * items.enabled
    return items
