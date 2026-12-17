# Quality of Earnings Workbench

<!-- INLINE VIDEO URL -->

[![Preview of the Quality of Earnings Workbench dashboard](docs/media/demo-preview.gif)](docs/media/demo.mp4)

[▶ Watch the full demo with narration and captions (MP4, 1 min 12 sec)](docs/media/demo.mp4)

*See how much of last year's profit a buyer could expect to earn again and what that means for the price of the business.*

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-245777)
[![MIT licence](https://img.shields.io/badge/licence-MIT-00786e)](LICENSE)
[![Tests](https://github.com/uwaysm/qoe-workbench/actions/workflows/tests.yml/badge.svg)](https://github.com/uwaysm/qoe-workbench/actions/workflows/tests.yml)

## What it does

Before buying a small business, a private equity firm or search fund needs to know how much of last year's profit is likely to continue. That's the point of a quality of earnings review. In the sample business, hiring a manager to replace the owner would cost an extra A$48,000 a year. The tool starts with the seller's accounts and shows how that extra salary, a change in rent and one-off items affect earnings. Change any adjustment and the valuation updates straight away. The full review can be downloaded as a formatted Excel workbook.

## Why it matters

- **Tests the seller's assumptions.** If a legal bill could come up again, keep it in the costs and see how much that changes the valuation.
- **Shows what it costs to replace the owner.** Compare earnings after paying a manager a market salary with earnings for a buyer who takes on the job.
- **Gives the buyer questions to ask.** If the owner rents the premises from a related company, what would an independent landlord charge?
- **Easy to check.** Each adjustment has a reason and a reference to supporting evidence, so a partner can trace it back to the accounts.

## Screenshots

**The dashboard shows how five adjustments take reported earnings from A$364,960 to A$355,660.**

![Earnings chart showing the effects of the owner's salary, rent, a legal settlement, an insurance payout and private travel](docs/img/dashboard.png)

**The A$24,000 settlement in March 2025 traces back to line 304 of the general ledger.**

![Editable adjustments table with an Include checkbox, amount, reason and evidence reference for each entry](docs/img/detail.png)

**Sales peak in summer, and the share of sales left as earnings drops sharply in March 2025.**

![Monthly revenue and seasonal averages for 2024 and 2025 alongside a steady gross margin and a dip in the EBITDA margin](docs/img/charts.png)

**Five flags highlight items to check with the seller, including a relief grant and the legal settlement.**

![Full review showing large adjustments, two one-off items, dealings with related parties and swings in margins](docs/img/flags.png)

## Results at a glance

Figures from the bundled sample, **Westwind HVAC Services Pty Ltd, a fictional Perth business**. All amounts are in Australian dollars. EBITDA measures earnings before interest, tax, depreciation and amortisation.

| | January to December 2025 |
| --- | ---: |
| Revenue | A$2,032,000 |
| Revenue growth on 2024 | 6.0% |
| Reported EBITDA | A$364,960 |
| Reported EBITDA as a share of revenue | 18.0% |
| Net adjustments | −A$9,300 |
| Adjusted EBITDA | A$355,660 |
| Earnings for a working owner (SDE) | A$475,660 |
| Implied business value at 4.5 times adjusted EBITDA | A$1,600,470 |

In the demo, treating the A$24,000 legal settlement as a cost that could recur brings adjusted EBITDA down to A$331,660.

*The sample business and all its figures are fictional and for demonstration only.*

## Key features

- **Import the accounts** from CSV or Excel and check that each month's debits and credits balance.
- **Follow the earnings calculation** from reported to adjusted EBITDA in a step-by-step chart.
- **Test an adjustment** by switching it off without losing the reason or evidence reference.
- **Compare monthly sales and margins** across years to spot seasonal peaks and unusual costs.
- **Flag risks** such as a large share of sales coming from one customer or one month.
- **Estimate the business value** by choosing how many times annual adjusted earnings a buyer might pay.
- **Formatted Excel workbook** with seven sheets.
- **Works offline** with no accounts, API keys or paid services.

---

## For developers

### Quickstart

Python 3.11 or newer. Run these commands from the repository root.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
qoe analyse --tb data/sample/trial_balance.csv --adjustments data/sample/adjustments.csv --multiple 4.5 --out exports/qoe_report.xlsx
streamlit run app/streamlit_app.py
```

### Command line

```bash
qoe analyse --tb data/sample/trial_balance.csv --adjustments data/sample/adjustments.csv --multiple 4.5 --out exports/qoe_report.xlsx
qoe analyse --gl data/sample/general_ledger.csv --mapping data/sample/chart_of_accounts_map.yaml --adjustments data/sample/adjustments.csv --multiple 4.5
```

Choose either a trial balance (`--tb`) or a general ledger (`--gl`). The CLI prints the monthly earnings bridge, adjustments and flags. It uses the sample account mapping by default and applies adjustments only when supplied. Use `--multiple` to estimate enterprise value and `--out` to save the workbook. See `qoe analyse --help` for all options.

### Inputs and sample data

The [sample files](data/sample/) cover January 2024 to December 2025. Accounts and adjustments can be CSV or XLSX files. The importer reads the first Excel sheet.

- [Trial balance](data/sample/trial_balance.csv) uses monthly movements with `period` (YYYY-MM), `account_code`, `debit` and `credit`.
- [General ledger](data/sample/general_ledger.csv) uses `date` (YYYY-MM-DD) in place of `period`. Include `customer` to check how much revenue comes from each customer.
- [Account mapping](data/sample/chart_of_accounts_map.yaml) maps each account code to a category in a flat YAML file. Unmapped accounts are flagged and excluded from earnings.
- [Adjustments](data/sample/adjustments.csv) require `name`, `category`, `period`, `amount`, `direction`, `rationale` and `evidence`. Enter a non-negative amount in Australian dollars to the nearest cent and use `add-back` or `deduction` for the direction. Set the optional `enabled` field to `false` to exclude an entry.

### Modelling conventions

- Each month must balance to the cent. Credits less debits give income a positive sign and expenses a negative sign.
- Reported EBITDA includes non-operating items before adjustments. Annual statements use calendar years and calculate margins from annual totals.
- Adjusted EBITDA equals reported EBITDA plus enabled add-backs less enabled deductions, excluding the `sde` category.
- To calculate seller's discretionary earnings (SDE), use the `sde` category to add one working owner's market salary back to adjusted EBITDA.
- Headline figures cover up to the last twelve calendar months. With twelve consecutive months of data, enterprise value equals adjusted EBITDA for those months times the chosen multiple.
- Revenue growth compares each month with the same month a year earlier. The run rate is the month's revenue times twelve. The gap compares that figure with actual revenue over the last twelve months.

### Excel export

The seven sheets are Summary, Reported P&L monthly, Reported P&L annual, Adjustments, EBITDA bridge, Revenue and margin analysis, and Flags.

### Project layout

```
src/qoe_workbench/   ingest, mapping, statements, adjustments, bridge, analysis, flags, report, excel, cli
app/                 Streamlit dashboard
data/sample/         trial balance, general ledger, account mapping and adjustments
scripts/             demo recorder and screenshot capture
tests/               pytest suite
```

### Tests and CI

```bash
pytest -q
```

44 offline tests cover imports, account mapping, earnings, adjustments, revenue trends, flags, the Excel workbook, the CLI, the dashboard and the demo. Four recording tests require the optional dependencies in [scripts/requirements-demo.txt](scripts/requirements-demo.txt). GitHub Actions runs pytest on Python 3.11 and 3.12 for pushes and pull requests.

### Demo video

`python scripts/record_demo.py` records the narrated walkthrough to `docs/media/demo.mp4` and `docs/media/demo-preview.gif`. It uses Playwright with Chromium, Pillow, Piper with a local voice model, and FFmpeg. Use `--voice` to supply a local `.onnx` file. `python scripts/capture_screenshots.py <app-url>` refreshes the screenshots from a running dashboard.

## Licence

[MIT licence](LICENSE) © 2026 Uways Minty · [Project on GitHub](https://github.com/uwaysm/qoe-workbench)
