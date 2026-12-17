"""Fictional Westwind sample fixtures."""

import pandas as pd
import pytest

from qoe_workbench.ingest import load_ledger, read_table
from qoe_workbench.mapping import SAMPLE, map_accounts
from qoe_workbench.report import Report, analyse


@pytest.fixture
def ledger() -> pd.DataFrame:
    return map_accounts(load_ledger(SAMPLE / "general_ledger.csv", "gl"),
                        SAMPLE / "chart_of_accounts_map.yaml")


@pytest.fixture
def rows() -> pd.DataFrame:
    return read_table(SAMPLE / "adjustments.csv")


@pytest.fixture
def report(ledger: pd.DataFrame, rows: pd.DataFrame) -> Report:
    return analyse(ledger, rows, 4.5)
