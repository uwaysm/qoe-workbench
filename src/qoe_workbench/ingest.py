"""Read monthly movements and dated transactions in AUD."""

from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile

import pandas as pd
from openpyxl.utils.exceptions import InvalidFileException

Source = Path | BytesIO


def read_table(source: Source) -> pd.DataFrame:
    """Keep account codes as text, including leading zeroes."""
    if source.name.lower().endswith(".xlsx"):
        try:
            return pd.read_excel(source, dtype=str, keep_default_na=False, engine="openpyxl")
        except (BadZipFile, InvalidFileException, KeyError) as exc:
            raise ValueError("Cannot read this Excel workbook.") from exc
    if not source.name.lower().endswith(".csv"):
        raise ValueError("Choose a CSV or XLSX file.")
    return pd.read_csv(source, dtype=str, keep_default_na=False)


def require(frame: pd.DataFrame, columns: list[str]) -> None:
    missing = sorted(set(columns) - set(frame))
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")


def cents(value: object) -> int:
    """Reject negative, non-finite and fractional cent amounts."""
    try:
        amount = Decimal(str(value))
        if amount.is_finite() and 0 <= amount < 10**13 and amount * 100 == int(amount * 100):
            return int(amount * 100)
    except InvalidOperation:
        pass
    raise ValueError(f"Expected a non-negative AUD amount in whole cents, got {value!r}")


def periods(values: pd.Series) -> pd.Series:
    if not values.astype(str).str.fullmatch(r"\d{4}-\d{2}").all():
        raise ValueError("Use YYYY-MM for each period.")
    return pd.to_datetime(values, format="%Y-%m").dt.strftime("%Y-%m")


def load_ledger(source: Source, kind: str) -> pd.DataFrame:
    """Balance each month in integer cents before converting to AUD."""
    frame = read_table(source)
    if frame.empty:
        raise ValueError("The ledger is empty.")
    require(frame, ["date" if kind == "gl" else "period", "account_code", "debit", "credit"])
    if kind == "gl":
        if not frame.date.str.fullmatch(r"\d{4}-\d{2}-\d{2}(?:[ T].+)?").all():
            raise ValueError("Each transaction needs a date in YYYY-MM-DD format.")
        dates = pd.to_datetime(frame["date"], format="ISO8601")
        frame["period"] = dates.dt.strftime("%Y-%m")
    else:
        frame["period"] = periods(frame.period)
    frame["account_code"] = frame.account_code.str.strip()
    if frame.account_code.eq("").any():
        raise ValueError("Each row needs an account code.")
    net = frame.credit.replace("", "0").map(cents) - frame.debit.replace("", "0").map(cents)
    totals = net.groupby(frame.period).sum()
    if totals.ne(0).any():
        raise ValueError("Debits and credits do not balance in " + ", ".join(totals[totals != 0].index))
    frame["net"] = net / 100
    return frame
