# SPEC.md: Quality of Earnings Workbench

## Purpose
Helps diligence normalise reported profit into adjusted EBITDA or SDE: owner salary above or below market, related-party rent, one-off items and non-operating income or expenses, each with a note and evidence reference. It includes revenue and margin analysis and risk flags, with an audit trail of adjustments. It demonstrates quality of earnings judgement and clear documentation.

Portfolio project by Uways Minty, aimed at search fund (ETA), private equity and boutique M&A analyst and intern roles.

## Stack
- Python 3.11+
- pandas
- openpyxl for Excel import/export
- PyYAML for mapping configuration
- Streamlit with Plotly (waterfall / bridge chart)
- pytest

## Repository layout
```
Pyproject.toml
.gitignore
README.md
LICENSE
AGENTS.md
SPEC.md
.github/workflows/tests.yml
Data/sample/trial_balance.csv
Data/sample/general_ledger.csv
Data/sample/adjustments.csv
Data/sample/chart_of_accounts_map.yaml
Src/qoe_workbench/
  __init__.py
  ingest.py        # TB / GL import and validation
  mapping.py       # account mapping to P&L categories
  statements.py    # monthly/annual P&L build
  adjustments.py   # normalisation adjustments
  bridge.py        # EBITDA bridge data
  analysis.py      # revenue and margin analysis
  flags.py         # risk flags
  excel.py
  cli.py
App/streamlit_app.py
Tests/
```

## Common engineering requirements
- `pyproject.toml`: package `qoe_workbench`, Python >= 3.11, dependencies, `dev` extra with pytest, console script `qoe`.
- `src/qoe_workbench/`: package modules with type hints.
- `app/streamlit_app.py`: Streamlit UI.
- `.github/workflows/tests.yml`: on push and pull_request, Python 3.11 and 3.12 matrix, `pip install -e ".[dev]"`, `pytest`.
- `tests/`: pytest, fast, offline.
- `.gitignore` already ignores `.venv/`, caches, `exports/`.
- Minimal `README.md` already exists; keep it minimal.

## Sample data (fictional, AUD)
A fictional Perth HVAC services business, e.g. "Westwind HVAC Services Pty Ltd":
- Trial balance by month for 24–36 months (account code, account name, debit, credit), which balances (total debits = credits).
- General ledger extract with dated transactions, including some one-off items (e.g. legal settlement, insurance payout, COVID-style grant), related-party rent above market, owner salary below market, personal expenses through the business, non-operating interest income.
- Chart of accounts mapping to standard categories (revenue, COGS, wages, rent, other opex, D&A, interest, tax, non-operating).
- Adjustments file: adjustment name, category, period, amount, direction, rationale, evidence reference (e.g. "GL line 1423").
Label all files as fictional sample data.

All sample data must be clearly fictional and labelled as sample data.

## Functional requirements
1. **Import.** Load trial balance and GL from CSV/Excel; validate debits equal credits; map accounts to categories via YAML mapping; report unmapped accounts.
2. **Reported P&L.** Build monthly and annual P&L, reported EBITDA and margins.
3. **Adjustments.** Apply normalisation adjustments (owner remuneration to market, related-party rent to market, one-off income/expenses, non-operating items, personal expenses). Each adjustment keeps its rationale and evidence reference. Support add-backs and deductions.
4. **Adjusted EBITDA / SDE.** Reported EBITDA to adjusted EBITDA to SDE bridge, by period.
5. **Bridge chart.** Waterfall from reported EBITDA to adjusted EBITDA.
6. **Revenue and margin analysis.** Monthly revenue trend, year-on-year growth, gross margin and EBITDA margin trends, seasonality, run-rate vs last twelve months (LTM).
7. **Flags.** Large one-off items, margin volatility, adjustments above a % of EBITDA, customer or month concentration if data allows, related-party items, unmapped accounts.
8. **Valuation link.** Optional implied enterprise value at a chosen multiple of adjusted EBITDA.

## Interfaces

### CLI (`qoe`)
```bash
Qoe analyse --tb data/sample/trial_balance.csv --adjustments data/sample/adjustments.csv --out exports/qoe_report.xlsx
Qoe analyse --gl data/sample/general_ledger.csv --mapping data/sample/chart_of_accounts_map.yaml --multiple 4.5
```
Print reported vs adjusted EBITDA by period, the list of adjustments, and flags.

### Streamlit UI (`app/streamlit_app.py`)
- Upload TB/GL and adjustments or use sample data.
- KPI cards: reported EBITDA, adjusted EBITDA, SDE, adjustment total, implied value at a multiple.
- EBITDA bridge waterfall chart.
- Adjustments table with rationale and evidence, editable in the UI (add/remove/toggle).
- Revenue and margin trend charts.
- Flags list.
- Excel download.
- Works offline.

### Excel export
Sheets: Reported P&L (monthly and annual), Adjustments (with rationale and evidence), EBITDA bridge, Revenue and margin analysis, Flags, Summary. Formatted headers, AUD formats, percentages, frozen headers.

## Tests (pytest)
- TB import and balance validation.
- Account mapping and unmapped account reporting.
- Reported EBITDA calculation.
- Each adjustment type applied correctly, including deductions.
- Bridge sums from reported to adjusted EBITDA.
- LTM and growth calculations.
- Flag rules.
- Excel export sheets.
- CLI smoke test.

Tests must be fast and need no network.

## Acceptance criteria
- `pip install -e ".[dev]"` works and `pytest -q` passes.
- The CLI and Streamlit UI run offline on the sample data.
- - The bridge from reported to adjusted EBITDA reconciles and is charted.
- Excel export includes adjustments with rationale and evidence.
- CI workflow passes on GitHub Actions.
- No secrets, emails, phone numbers or 0X Technologies figures anywhere.
