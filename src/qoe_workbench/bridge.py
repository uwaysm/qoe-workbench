"""Reconcile earnings and build the adjustment waterfall."""

import pandas as pd
import plotly.graph_objects as go


def reconcile(pnl: pd.DataFrame, items: pd.DataFrame) -> pd.DataFrame:
    """Reserve the sde category for working-owner remuneration after normalisation."""
    result = pd.DataFrame({"reported": pnl.ebitda})
    owner = items.category.eq("sde")
    for name, rows in [("adjustments", items[~owner]), ("owner_addback", items[owner])]:
        result[name] = rows.groupby("period").impact.sum().reindex(pnl.index, fill_value=0)
    result["adjusted"] = result.reported + result.adjustments
    result["sde"] = result.adjusted + result.owner_addback
    return result[["reported", "adjustments", "adjusted", "owner_addback", "sde"]].round(2)


def waterfall(reported: float, items: pd.DataFrame) -> go.Figure:
    active = items[items.enabled & items.category.ne("sde")]
    changes = active.groupby("name", sort=False).impact.sum()
    labels = ["Reported", *changes.index, "Adjusted"]
    values = [reported, *changes, reported + changes.sum()]
    chart = go.Figure(go.Waterfall(
        x=list(range(len(labels))), y=values,
        measure=["absolute", *(["relative"] * len(changes)), "total"],
        text=[f"${v:,.0f}" for v in values], textposition="outside",
        increasing={"marker": {"color": "#008574"}},
        decreasing={"marker": {"color": "#CC583C"}},
        totals={"marker": {"color": "#24496B"}},
        connector={"line": {"color": "#AEBCC4"}},
        hovertext=labels, hovertemplate="%{hovertext}<br>AUD $%{y:,.2f}<extra></extra>",
    ))
    chart.update_xaxes(tickvals=list(range(len(labels))), ticktext=labels)
    return chart.update_layout(yaxis_title="AUD", margin=dict(t=35, b=20), height=360)
