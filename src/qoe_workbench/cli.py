"""Command-line quality of earnings report."""

import argparse
from pathlib import Path

import pandas as pd

from .adjustments import FIELDS
from .excel import workbook
from .ingest import load_ledger, read_table
from .mapping import SAMPLE, map_accounts
from .report import analyse, aud


def main() -> None:
    parser = argparse.ArgumentParser(prog="qoe")
    command = parser.add_subparsers(required=True).add_parser("analyse")
    sources = command.add_mutually_exclusive_group(required=True)
    sources.add_argument("--tb", type=Path)
    sources.add_argument("--gl", type=Path)
    command.add_argument("--mapping", type=Path, default=SAMPLE / "chart_of_accounts_map.yaml")
    command.add_argument("--adjustments", type=Path)
    command.add_argument("--multiple", type=float)
    command.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        ledger = load_ledger(args.tb or args.gl, "tb" if args.tb else "gl")
        rows = read_table(args.adjustments) if args.adjustments else pd.DataFrame(columns=FIELDS)
        report = analyse(map_accounts(ledger, args.mapping), rows, args.multiple)
        print("EBITDA bridge (AUD)")
        print(report.bridge.to_string(float_format=aud))
        print("\nAdjustments")
        for row in report.items.itertuples():
            status = row.direction if row.enabled else "excluded"
            print(f"{row.period} {row.name} ({row.category}, {status}) {aud(row.amount)} "
                  f"— {row.rationale} [{row.evidence}]")
        if report.items.empty:
            print("None supplied")
        print("\nFlags", *report.flags, sep="\n")
        if "enterprise_value" in report.summary:
            print(f"Implied enterprise value ({args.multiple:g}× LTM adjusted EBITDA): "
                  f"{aud(report.summary['enterprise_value'])}")
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_bytes(workbook(report))
            print(f"Saved {args.out}")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
