"""Fixed-tenor (per-contract) time series for a single product.

For a chosen product, plot every contract that exists in the data window as its
own line. Three stacked Plotly subplots:
  - settle price
  - open interest
  - volume
Each contract is drawn only over the dates it actually traded. Colours go from
purple (earliest delivery) -> yellow (latest delivery) on a Turbo colormap.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from dce_analysis import EXCHANGES, _parse_symbol, fetch_all_bars


def plot_per_contract_panels(
    bars: pd.DataFrame,
    product: str,
    product_label: str | None = None,
    savepath: str | None = None,
) -> go.Figure:
    """3-row Plotly figure of every individual contract for `product`."""
    df = bars.copy()
    df["variety"] = df["symbol"].map(lambda s: _parse_symbol(s)[0])
    df = df[df["variety"] == product].copy()
    if df.empty:
        raise ValueError(f"no bars found for product {product!r}")

    df["_yymm"] = df["symbol"].map(lambda s: _parse_symbol(s)[1])
    df["date"] = pd.to_datetime(df["date"])
    for col in ("settle", "hold", "volume"):
        df[col] = pd.to_numeric(df[col], errors="coerce")

    contracts = sorted(df["symbol"].unique(), key=lambda s: _parse_symbol(s)[1])
    n = max(len(contracts) - 1, 1)
    colors = px.colors.sample_colorscale("Turbo", [i / n for i in range(len(contracts))])

    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        row_heights=[0.4, 0.3, 0.3],
        vertical_spacing=0.04,
        subplot_titles=("Settle price", "Open interest", "Volume"),
    )

    rows = [("settle", 1), ("hold", 2), ("volume", 3)]
    for contract, color in zip(contracts, colors):
        cdf = df[df["symbol"] == contract].sort_values("date")
        for field, row in rows:
            fig.add_trace(
                go.Scatter(
                    x=cdf["date"],
                    y=cdf[field],
                    mode="lines",
                    name=contract,
                    legendgroup=contract,
                    showlegend=(row == 1),
                    line=dict(color=color, width=1.0),
                    hovertemplate=(
                        f"<b>{contract}</b><br>"
                        "%{x|%Y-%m-%d}<br>%{y:,.2f}<extra></extra>"
                    ),
                ),
                row=row, col=1,
            )

    label = product_label or product
    fig.update_layout(
        title=f"{label} — per-contract time series ({len(contracts)} contracts)",
        height=900,
        width=1400,
        hovermode="closest",
        legend=dict(
            orientation="v", yanchor="top", y=1.0, x=1.02, xanchor="left",
            font=dict(size=9), itemwidth=30,
        ),
        margin=dict(l=60, r=160, t=70, b=40),
    )
    fig.update_yaxes(title_text="Settle", row=1, col=1)
    fig.update_yaxes(title_text="OI", row=2, col=1)
    fig.update_yaxes(title_text="Volume", row=3, col=1)
    fig.update_xaxes(title_text="Date", row=3, col=1)

    if savepath:
        fig.write_html(savepath, include_plotlyjs="cdn")
        print(f"saved to {savepath}")
    return fig


def resolve_product_name(code: str) -> str:
    """Look up the English name across all exchanges."""
    for exch, name_map in EXCHANGES.items():
        if code in name_map:
            return f"{name_map[code]} ({exch}:{code})"
    return code


if __name__ == "__main__":
    product = "M"  # change to any variety in dce_analysis.EXCHANGES
    start, end = "20210102", "20260511"

    bars = fetch_all_bars(start, end, varieties=(product,))
    print(f"fetched {len(bars):,} bars for {product}")

    plot_per_contract_panels(
        bars,
        product=product,
        product_label=resolve_product_name(product),
        savepath=f"{product}_per_contract_panels.html",
    )
