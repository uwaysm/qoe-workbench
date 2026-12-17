"""Map account codes using the flat YAML chart of accounts."""

from pathlib import Path

import pandas as pd
import yaml

from .ingest import Source

SAMPLE = Path(__file__).resolve().parents[2] / "data" / "sample"
CATEGORIES = ["revenue", "cogs", "wages", "rent", "other_opex", "da", "interest",
              "tax", "non_operating", "balance_sheet"]


def map_accounts(ledger: pd.DataFrame, source: Source) -> pd.DataFrame:
    content = source.read_bytes() if isinstance(source, Path) else source.getvalue()
    try:
        # A code such as 0010 must stay text, even when unquoted.
        mapping = yaml.load(content, Loader=yaml.BaseLoader)
    except yaml.YAMLError as exc:
        raise ValueError("Invalid YAML account mapping.") from exc
    if not isinstance(mapping, dict) or not mapping or any(v not in CATEGORIES for v in mapping.values()):
        raise ValueError("Map account codes to one of " + ", ".join(CATEGORIES))
    categories = ledger.account_code.map(mapping)
    return ledger.assign(category=categories.fillna("unmapped"))
