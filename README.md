# Quality of Earnings Workbench

Review reported and normalised earnings, margins and diligence flags offline in AUD.

From the repository root with Python 3.11+ run

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
streamlit run app/streamlit_app.py
```

For a fictional sample report run

```bash
qoe analyse --tb data/sample/trial_balance.csv --adjustments data/sample/adjustments.csv --out exports/qoe_report.xlsx
qoe analyse --gl data/sample/general_ledger.csv --mapping data/sample/chart_of_accounts_map.yaml --multiple 4.5
```
