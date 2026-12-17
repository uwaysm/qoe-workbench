"""Interactive, offline quality of earnings review."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from qoe_workbench.adjustments import DIRECTIONS, FIELDS, prepare
from qoe_workbench.bridge import waterfall
from qoe_workbench.excel import workbook
from qoe_workbench.ingest import Source, load_ledger, read_table
from qoe_workbench.mapping import SAMPLE, map_accounts
from qoe_workbench.report import Report, analyse, aud

st.set_page_config(page_title="Quality of Earnings Workbench", layout="wide")


def inputs() -> tuple[pd.DataFrame, pd.DataFrame, float | None, str]:
    st.subheader("Review settings")
    sample = st.segmented_control("Source", ["Sample", "Upload"], default="Sample",
                                  selection_mode="single", required=True) == "Sample"
    kind = st.radio("Accounts", ["Trial balance", "General ledger"])
    tb = kind == "Trial balance"
    source: Source
    if sample:
        source = SAMPLE / ("trial_balance.csv" if tb else "general_ledger.csv")
        mapping = SAMPLE / "chart_of_accounts_map.yaml"
        adjustments = SAMPLE / "adjustments.csv"
        label = "Westwind HVAC Services Pty Ltd · Perth · Fictional sample"
    else:
        source = st.file_uploader(kind, type=["csv", "xlsx"])
        mapping = st.file_uploader("Account mapping", type=["yaml", "yml"])
        adjustments = st.file_uploader("Adjustments (optional)", type=["csv", "xlsx"])
        with st.expander("Input guide"):
            st.write("Use monthly movements with account_code, account_name, debit, credit "
                     "and period (YYYY-MM) or date (YYYY-MM-DD) for ledger transactions. "
                     "Include customer for concentration checks. Use the first Excel sheet.")
            st.code((SAMPLE / "chart_of_accounts_map.yaml").read_text(), language="yaml")
            st.write("Adjustment columns")
            st.code(", ".join(FIELDS), wrap_lines=True)
        if source is None or mapping is None:
            st.info("Choose an accounts file and its YAML mapping.")
            st.stop()
        label = source.name
    multiple = None
    if st.toggle("Estimate enterprise value", value=True):
        multiple = st.number_input("LTM adjusted EBITDA multiple", 0.0, value=4.5, step=0.5)
    ledger = map_accounts(load_ledger(source, "tb" if tb else "gl"), mapping)
    rows = read_table(adjustments) if adjustments else pd.DataFrame(columns=FIELDS)
    return ledger, prepare(rows, pd.Index(ledger.period.unique())), multiple, label


def editor(rows: pd.DataFrame, months: list[str]) -> pd.DataFrame:
    st.caption("Add rows at the bottom or select rows to delete. Untick Include to keep "
               "evidence without applying the amount. Use sde only for the normalised "
               "working-owner salary add-back. Other categories affect adjusted EBITDA.")
    categories = ["owner", "related-party", "one-off", "personal", "non-operating", "other", "sde"]
    categories.extend(c for c in rows.category.unique() if c not in categories)
    return st.data_editor(
        rows[["enabled", *FIELDS]], hide_index=True, num_rows="dynamic", width="stretch",
        column_config={
            "enabled": st.column_config.CheckboxColumn("Include", default=True, required=True),
            "period": st.column_config.SelectboxColumn("Month", options=months, required=True),
            "direction": st.column_config.SelectboxColumn("Direction", options=list(DIRECTIONS),
                                                        required=True),
            "category": st.column_config.SelectboxColumn(
                "Category", options=categories, required=True),
            "amount": st.column_config.NumberColumn("AUD", min_value=0., step=.01, required=True),
            "rationale": st.column_config.TextColumn("Rationale", width="large", required=True),
            "evidence": st.column_config.TextColumn("Evidence", required=True),
            "name": st.column_config.TextColumn("Adjustment", required=True),
        },
    )


def overview(report: Report) -> None:
    summary = report.summary
    st.caption(f"{summary['period']}  /  AUD  /  Latest available months, up to twelve")
    metrics = {"reported": "Reported EBITDA", "adjustments": "Net adjustments",
               "adjusted": "Adjusted EBITDA", "sde": "SDE", "enterprise_value": "Enterprise value"}
    for column, (key, name) in zip(st.columns(5), metrics.items()):
        column.metric(name, aud(summary[key]) if key in summary else "—",
                      border=True)


def show_trends(data: pd.DataFrame) -> None:
    sales, margins = st.columns(2)
    with sales:
        st.subheader("Monthly revenue")
        chart = go.Figure(go.Bar(x=data.index, y=data.revenue, marker_color="#246080",
                                 name="Revenue"))
        chart.add_scatter(x=data.index, y=data.seasonal_average, name="Calendar month mean",
                          line_color="#CB592D")
        chart.update_layout(yaxis_tickprefix="$", legend_orientation="h", height=330,
                            margin=dict(t=15, b=20))
        st.plotly_chart(chart)
    with margins:
        st.subheader("Reported margins")
        chart = go.Figure()
        for field, label, colour in [("gross_margin", "Gross", "#246080"),
                                     ("ebitda_margin", "EBITDA", "#008574")]:
            chart.add_scatter(x=data.index, y=data[field], name=label, line_color=colour)
        chart.update_layout(yaxis_tickformat=".0%", legend_orientation="h", height=330,
                            margin=dict(t=15, b=20))
        st.plotly_chart(chart)
    st.caption("Run rate annualises the current month. The gap compares it with trailing "
               "twelve-month revenue. Growth compares the same month a year earlier.")
    st.dataframe(data.style.format({c: "{:.1%}" if c.endswith(("margin", "growth")) else aud
                                    for c in data}, na_rep="—"))


def main() -> None:
    st.html("""
        <style>
        [data-testid="stMetric"] {container-type: inline-size}
        [data-testid="stMetricValue"] {font-size: clamp(1rem, 13cqw, 1.8rem)}
        </style>
    """)
    st.title("Quality of Earnings Workbench")
    with st.sidebar:
        ledger, rows, multiple, label = inputs()
    st.caption(label)
    kpis = st.container()
    bridge, adjustments, trends, flags, statements = st.tabs(
        ["Earnings bridge", "Adjustments", "Revenue & margins", "Flags", "Reported P&L"])
    with adjustments:
        edited = editor(rows, sorted(ledger.period.unique()))
    report = analyse(ledger, edited, multiple)
    with kpis:
        if "unmapped" in ledger.category.values:
            st.warning("Unmapped accounts excluded from earnings. Check Flags before using these figures.")
        overview(report)
    with bridge:
        st.subheader("EBITDA bridge")
        st.plotly_chart(waterfall(report.summary["reported"], report.summary_items))
        st.caption("All months · SDE adds back normalised working-owner pay after EBITDA adjustments.")
        st.dataframe(report.bridge.style.format(aud))
    with trends:
        show_trends(report.analysis)
    with flags:
        st.subheader("Review flags · full history")
        for message in report.flags:
            st.warning(message)
        if not report.flags:
            st.success("No screening thresholds triggered.")
    with statements:
        st.caption("Calendar years · Expenses are negative. Reported EBITDA includes "
                   "non-operating items before normalisation and excludes interest, tax and D&A.")
        for name, pnl in [("Annual", report.annual), ("Monthly", report.monthly)]:
            st.subheader(name)
            st.dataframe(pnl.style.format({c: "{:.1%}" if c.endswith("margin") else aud
                                           for c in pnl}, na_rep="—"))
    st.sidebar.download_button("Download Excel report", workbook(report), "qoe_report.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                               type="primary", width="stretch")
    st.sidebar.caption(f"{len(report.flags)} review flags · All calculations run locally.")


try:
    main()
except (ValueError, OSError) as error:
    st.error(str(error))
