"""Build a {date: [tradeable DCE contracts]} mapping from Sina daily bars.

Why this exists instead of `ak.get_futures_daily(market="DCE")`:
DCE's public JSON endpoint now sits behind a JS-cookie WAF (HTTP 412),
so akshare's DCE backend is broken. Sina's per-contract daily endpoint
still works for both live and expired contracts, so we enumerate
candidate (variety, YYMM) symbols and invert their date columns.
"""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from typing import Literal

import akshare as ak
import matplotlib
import pandas as pd

matplotlib.use("Agg")  # non-GUI backend; needed because ThreadPoolExecutor + TkAgg deadlocks

# Standard futures month codes (CME convention, used widely in commodity desks)
MONTH_CODES: dict[str, int] = {
    "F": 1, "G": 2, "H": 3, "J": 4, "K": 5, "M": 6,
    "N": 7, "Q": 8, "U": 9, "V": 10, "X": 11, "Z": 12,
}

RankBy = Literal["expiry", "open_interest", "volume"]

# Variety code -> English product name, grouped by exchange.
# Includes some delisted products so historical bars don't silently drop.
EXCHANGES: dict[str, dict[str, str]] = {
    "DCE": {
        "A": "Soybean No.1", "B": "Soybean No.2", "M": "Soybean Meal",
        "Y": "Soybean Oil", "P": "Palm Oil", "C": "Corn", "CS": "Corn Starch",
        "JD": "Egg", "L": "LLDPE", "V": "PVC", "PP": "Polypropylene",
        "J": "Coke", "JM": "Coking Coal", "I": "Iron Ore",
        "EG": "Ethylene Glycol", "EB": "Styrene", "PG": "LPG",
        "LH": "Live Hog", "RR": "Japonica Rice", "FB": "Fiberboard",
        "BB": "Plywood",
    },
    "ZCE": {
        "CF": "Cotton", "SR": "Sugar", "TA": "PTA", "OI": "Rapeseed Oil",
        "MA": "Methanol", "FG": "Glass", "RM": "Rapeseed Meal",
        "SF": "Ferrosilicon", "SM": "Manganese Silicon", "CY": "Cotton Yarn",
        "ZC": "Thermal Coal", "AP": "Apple", "CJ": "Red Date",
        "UR": "Urea", "SA": "Soda Ash", "PF": "PTA Short Fiber",
        "PK": "Peanut", "RS": "Rapeseed", "WH": "Strong Wheat",
        "JR": "Japonica Rice", "LR": "Late Indica Rice", "PM": "Common Wheat",
        "RI": "Early Indica Rice", "SH": "Caustic Soda",
    },
    "SHFE": {
        "CU": "Copper", "AL": "Aluminum", "ZN": "Zinc", "PB": "Lead",
        "NI": "Nickel", "SN": "Tin", "AU": "Gold", "AG": "Silver",
        "RB": "Steel Rebar", "HC": "Hot-rolled Coil", "WR": "Wire Rod",
        "SS": "Stainless Steel", "FU": "Fuel Oil", "BU": "Bitumen",
        "RU": "Natural Rubber", "SP": "Paper Pulp", "AO": "Alumina",
        "BR": "Butadiene Rubber",
    },
    "INE": {
        "SC": "Crude Oil", "LU": "Low-Sulfur Fuel Oil", "NR": "TSR20 Rubber",
        "BC": "Intl Copper", "EC": "Container Shipping Index",
    },
    "GFEX": {
        "SI": "Industrial Silicon", "LC": "Lithium Carbonate",
        "PS": "Polysilicon",
    },
}

# Back-compat: existing functions reference DCE_VARIETIES as their default.
DCE_VARIETIES: tuple[str, ...] = tuple(EXCHANGES["DCE"].keys())


def _candidate_yymm(start: date, end: date) -> list[str]:
    """Delivery months that could plausibly be tradeable somewhere in [start, end].

    Contracts list ~12 months ahead, so we widen the window by a year on each side.
    """
    months: list[str] = []
    y0, y1 = start.year - 1, end.year + 1
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            months.append(f"{y % 100:02d}{m:02d}")
    return months


def _fetch_one(symbol: str) -> pd.DataFrame | None:
    """Fetch Sina daily bars for `symbol`, or None if the contract doesn't exist."""
    try:
        df = ak.futures_zh_daily_sina(symbol=symbol)
    except Exception:
        return None
    if df is None or df.empty:
        return None
    df = df.copy()
    df["symbol"] = symbol
    return df


def fetch_all_bars(
    start_date: str,
    end_date: str,
    varieties: tuple[str, ...] = DCE_VARIETIES,
    max_workers: int = 12,
) -> pd.DataFrame:
    """Fetch daily bars for every plausible DCE contract in the window.

    Returns a long DataFrame with columns [date, symbol, open, high, low, close,
    volume, hold, settle], already filtered to [start_date, end_date].
    """
    start = pd.to_datetime(start_date).date()
    end = pd.to_datetime(end_date).date()
    symbols = [f"{v}{yymm}" for v in varieties for yymm in _candidate_yymm(start, end)]

    frames: list[pd.DataFrame] = []
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(_fetch_one, s): s for s in symbols}
        for fut in as_completed(futures):
            df = fut.result()
            if df is not None:
                frames.append(df)

    if not frames:
        return pd.DataFrame(
            columns=["date", "symbol", "open", "high", "low", "close",
                     "volume", "hold", "settle"]
        )

    out = pd.concat(frames, ignore_index=True)
    out["date"] = pd.to_datetime(out["date"]).dt.date
    out = out[(out["date"] >= start) & (out["date"] <= end)]
    return out.reset_index(drop=True)


def tradeable_contracts_by_day(
    start_date: str,
    end_date: str,
    varieties: tuple[str, ...] = DCE_VARIETIES,
) -> dict[str, list[str]]:
    """Return {YYYY-MM-DD: [contract_symbols]} for every trading day in [start, end]."""
    bars = fetch_all_bars(start_date, end_date, varieties=varieties)
    return (
        bars.groupby(bars["date"].astype(str))["symbol"]
            .apply(lambda s: sorted(s.unique().tolist()))
            .to_dict()
    )


def _parse_symbol(s: str) -> tuple[str, int]:
    """'M2405' -> ('M', 2405). Splits leading alpha prefix from YYMM digits."""
    i = 0
    while i < len(s) and s[i].isalpha():
        i += 1
    return s[:i], int(s[i:])


def _order_one_day(
    day_df: pd.DataFrame,
    today_yymm: int,
    rank_by: RankBy,
    allowed_months: set[int] | None,
) -> list[str]:
    """Return contracts for one (variety, date), ordered M1, M2, ..."""
    active = day_df[day_df["_yymm"] >= today_yymm]
    if active.empty:
        return []

    if allowed_months:
        is_allowed = active["_yymm"].mod(100).isin(allowed_months)
        prefix = active[is_allowed].sort_values("_yymm")
        rest = active[~is_allowed].sort_values("_yymm")
        return prefix["symbol"].tolist() + rest["symbol"].tolist()

    if rank_by == "open_interest":
        return active.sort_values("hold", ascending=False)["symbol"].tolist()
    if rank_by == "volume":
        return active.sort_values("volume", ascending=False)["symbol"].tolist()
    return active.sort_values("_yymm")["symbol"].tolist()


def build_rolling_tenor_panel(
    bars: pd.DataFrame,
    max_tenor: int = 12,
    rank_by: RankBy = "expiry",
    month_codes: list[str] | None = None,
) -> pd.DataFrame:
    """Build the rolling-tenor reference panel.

    Index: trading date.
    Columns: MultiIndex (product, tenor) where product is the DCE variety code
        ('M', 'A', 'I', ...) and tenor is 'M1', 'M2', ..., f'M{max_tenor}'.
    Values: the contract symbol active for that (date, product, tenor) slot, or NaN
        if fewer than `max_tenor` contracts are tradeable that day.

    Args:
        bars: long-format daily bars from `fetch_all_bars`.
        max_tenor: how many tenor slots to expose per product.
        rank_by: ranking when `month_codes` is not provided.
            - 'expiry': front month (smallest YYMM) first
            - 'open_interest': highest OI first
            - 'volume': highest volume first
        month_codes: optional list of month-code letters (F=Jan, G=Feb, ..., Z=Dec).
            Contracts whose delivery month is in this set fill M1, M2, ... in
            calendar order from the current date. Remaining tenor slots fall back
            to expiry order over the unused contracts.
    """
    allowed_months: set[int] | None = None
    if month_codes:
        allowed_months = {MONTH_CODES[c.upper()] for c in month_codes}

    df = bars.copy()
    parsed = df["symbol"].map(_parse_symbol)
    df["variety"] = parsed.map(lambda p: p[0])
    df["_yymm"] = parsed.map(lambda p: p[1])

    tenor_labels = [f"M{i + 1}" for i in range(max_tenor)]
    varieties = sorted(df["variety"].unique())
    dates = sorted(df["date"].unique())
    columns = pd.MultiIndex.from_product(
        [varieties, tenor_labels], names=["product", "tenor"]
    )
    out = pd.DataFrame(index=pd.Index(dates, name="date"), columns=columns, dtype=object)

    for (d, v), grp in df.groupby(["date", "variety"], sort=False):
        today_yymm = (d.year % 100) * 100 + d.month
        ordered = _order_one_day(grp, today_yymm, rank_by, allowed_months)[:max_tenor]
        for i, sym in enumerate(ordered):
            out.at[d, (v, tenor_labels[i])] = sym

    return out


def top_n_oi_by_product(bars: pd.DataFrame, top_n: int = 3) -> pd.DataFrame:
    """Daily open interest summed over the top-N contracts by OI within each product.

    Returns a wide DataFrame: index=date, columns=product, values=summed OI.
    """
    df = bars.copy()
    df["variety"] = df["symbol"].map(lambda s: _parse_symbol(s)[0])
    df["hold"] = pd.to_numeric(df["hold"], errors="coerce").fillna(0)

    ranked = df.sort_values(["date", "variety", "hold"], ascending=[True, True, False])
    top = ranked.groupby(["date", "variety"], sort=False).head(top_n)
    daily = top.groupby(["date", "variety"])["hold"].sum().unstack("variety")
    daily.index = pd.to_datetime(daily.index)
    return daily.sort_index()


def plot_oi_seasonality(
    bars: pd.DataFrame,
    top_n: int = 3,
    products: list[str] | None = None,
    ncols: int = 4,
    figsize: tuple[float, float] | None = None,
    savepath: str | None = None,
):
    """One subplot per product: x=day-of-year, y=normalized total OI, one line per year.

    Normalization: each year's series is rebased so its first observation = 1.0.
    """
    import matplotlib.pyplot as plt

    daily = top_n_oi_by_product(bars, top_n=top_n)
    if products is not None:
        daily = daily.loc[:, [p for p in products if p in daily.columns]]
    daily = daily.dropna(axis=1, how="all")

    products_list = list(daily.columns)
    nrows = -(-len(products_list) // ncols)
    fig, axes = plt.subplots(
        nrows, ncols,
        figsize=figsize or (4 * ncols, 2.6 * nrows),
        sharex=True,
        squeeze=False,
    )

    years = sorted(daily.index.year.unique())
    cmap = plt.get_cmap("viridis")
    year_colors = {y: cmap(i / max(len(years) - 1, 1)) for i, y in enumerate(years)}
    latest_year = years[-1]

    month_starts = [pd.Timestamp(2001, m, 1).dayofyear for m in range(1, 13)]
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    for ax, product in zip(axes.flat, products_list):
        series = daily[product].dropna()
        for year in years:
            year_data = series[series.index.year == year]
            if year_data.empty:
                continue
            normed = year_data / year_data.iloc[0]
            doy = year_data.index.dayofyear
            is_latest = year == latest_year
            ax.plot(
                doy, normed,
                color="crimson" if is_latest else year_colors[year],
                lw=1.6 if is_latest else 0.9,
                alpha=1.0 if is_latest else 0.55,
                zorder=3 if is_latest else 2,
            )
        ax.axhline(1.0, color="grey", lw=0.6, ls="--", alpha=0.6)
        ax.set_title(product, fontsize=10)
        ax.set_xticks(month_starts)
        ax.set_xticklabels(month_labels, fontsize=7)
        ax.tick_params(axis="y", labelsize=7)
        ax.grid(True, alpha=0.25)

    for ax in axes.flat[len(products_list):]:
        ax.set_visible(False)

    handles = [
        plt.Line2D([0], [0], color=year_colors[y], lw=1.2, label=str(y))
        for y in years if y != latest_year
    ]
    handles.append(plt.Line2D([0], [0], color="crimson", lw=2, label=f"{latest_year} (current)"))
    fig.legend(handles=handles, loc="lower center", ncol=len(years),
               fontsize=8, frameon=False)

    fig.suptitle(
        f"DCE open-interest seasonality — top-{top_n} contracts/product, "
        f"rebased to year-start = 1.0",
        fontsize=12,
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.97])

    if savepath:
        fig.savefig(savepath, dpi=130, bbox_inches="tight")
        print(f"saved to {savepath}")
    return fig


def liquidity_share_by_tenor(
    bars: pd.DataFrame, top_n: int = 6, value: str = "hold"
) -> pd.DataFrame:
    """For each (product, tenor rank), share of that product's total OI / volume.

    Tenor rank is assigned per (date, product) by sorting `value` descending.
    Rows sum to 1.0 (within `top_n` tenors).
    """
    df = bars.copy()
    df["variety"] = df["symbol"].map(lambda s: _parse_symbol(s)[0])
    df[value] = pd.to_numeric(df[value], errors="coerce").fillna(0)

    ranked = df.sort_values(["date", "variety", value], ascending=[True, True, False])
    ranked["tenor"] = ranked.groupby(["date", "variety"]).cumcount() + 1
    ranked = ranked[ranked["tenor"] <= top_n]

    summed = (
        ranked.groupby(["variety", "tenor"])[value]
        .sum()
        .unstack("tenor")
        .reindex(columns=range(1, top_n + 1))
        .fillna(0)
    )
    totals = summed.sum(axis=1)
    return summed.div(totals.where(totals > 0), axis=0).fillna(0)


def liquidity_share_by_delivery_month(
    bars: pd.DataFrame, value: str = "hold"
) -> pd.DataFrame:
    """For each (product, delivery-month-of-year), share of that product's total OI / volume.

    Rows sum to 1.0 across the 12 months.
    """
    df = bars.copy()
    parsed = df["symbol"].map(_parse_symbol)
    df["variety"] = parsed.map(lambda p: p[0])
    df["delivery_month"] = parsed.map(lambda p: p[1] % 100)
    df[value] = pd.to_numeric(df[value], errors="coerce").fillna(0)

    summed = (
        df.groupby(["variety", "delivery_month"])[value]
        .sum()
        .unstack("delivery_month")
        .reindex(columns=range(1, 13))
        .fillna(0)
    )
    totals = summed.sum(axis=1)
    return summed.div(totals.where(totals > 0), axis=0).fillna(0)


def plot_liquidity_diagnostics(
    bars: pd.DataFrame,
    top_n: int = 6,
    min_total_oi: float = 1e5,
    savepath: str | None = None,
):
    """4-panel diagnostic: (tenor-slot, delivery-month) × (OI, volume).

    Each row = one product, each cell = share of that product's total OI/volume.
    Products with negligible total OI in the window are dropped.
    """
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    df = bars.copy()
    df["variety"] = df["symbol"].map(lambda s: _parse_symbol(s)[0])
    df["hold"] = pd.to_numeric(df["hold"], errors="coerce").fillna(0)
    keep = df.groupby("variety")["hold"].sum()
    active = sorted(keep[keep > min_total_oi].index)

    tenor_oi = liquidity_share_by_tenor(bars, top_n, "hold").loc[active]
    tenor_vol = liquidity_share_by_tenor(bars, top_n, "volume").loc[active]
    month_oi = liquidity_share_by_delivery_month(bars, "hold").loc[active]
    month_vol = liquidity_share_by_delivery_month(bars, "volume").loc[active]

    fig, axes = plt.subplots(
        2, 2,
        figsize=(14, max(4, 0.45 * len(active) * 2 + 2)),
        gridspec_kw={"width_ratios": [top_n, 12]},
    )

    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    def _draw(ax, data, col_labels, title):
        arr = data.values
        im = ax.imshow(arr, cmap="YlOrRd", vmin=0, vmax=arr.max(), aspect="auto")
        ax.set_xticks(range(len(col_labels)))
        ax.set_xticklabels(col_labels, fontsize=8)
        ax.set_yticks(range(len(data.index)))
        ax.set_yticklabels(data.index, fontsize=8)
        for i in range(arr.shape[0]):
            for j in range(arr.shape[1]):
                v = arr[i, j]
                if v < 0.005:
                    continue
                txt_color = "white" if v > arr.max() * 0.55 else "black"
                ax.text(j, i, f"{v * 100:.0f}", ha="center", va="center",
                        fontsize=7, color=txt_color)
        ax.set_title(title, fontsize=10)
        cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
        cbar.formatter = PercentFormatter(1.0, decimals=0)
        cbar.update_ticks()

    tenor_labels = [f"M{i + 1}" for i in range(top_n)]
    _draw(axes[0, 0], tenor_oi, tenor_labels, "OI share by tenor rank (M1 = highest-OI)")
    _draw(axes[0, 1], month_oi, month_labels, "OI share by delivery month")
    _draw(axes[1, 0], tenor_vol, tenor_labels, "Volume share by tenor rank")
    _draw(axes[1, 1], month_vol, month_labels, "Volume share by delivery month")

    fig.suptitle(
        "DCE liquidity diagnostics — where does the OI / volume sit?\n"
        "(values are % of product total; rows sum to ~100%)",
        fontsize=12,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.96])

    if savepath:
        fig.savefig(savepath, dpi=130, bbox_inches="tight")
        print(f"saved to {savepath}")
    return fig


def plot_delivery_month_shares(
    bars: pd.DataFrame,
    name_map: dict[str, str],
    exchange_label: str,
    savepath: str | None = None,
    min_total_oi: float = 1e4,
):
    """Two-panel figure for one exchange: OI share and Volume share by delivery month.

    Rows are products (English names), columns are Jan-Dec, values are % of that
    product's total OI / volume that sat in contracts of that delivery month
    over the full bar history. Products are sorted by total OI descending so
    the most-traded ones appear at the top.
    """
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    df = bars.copy()
    df["variety"] = df["symbol"].map(lambda s: _parse_symbol(s)[0])
    df["hold"] = pd.to_numeric(df["hold"], errors="coerce").fillna(0)
    totals = df.groupby("variety")["hold"].sum()
    active = totals[totals > min_total_oi].sort_values(ascending=False).index.tolist()
    if not active:
        print(f"  [{exchange_label}] no active products with OI > {min_total_oi:.0f}")
        return None

    oi_share = liquidity_share_by_delivery_month(bars, "hold").loc[active]
    vol_share = liquidity_share_by_delivery_month(bars, "volume").loc[active]

    english = [name_map.get(v, v) for v in active]
    oi_share.index = english
    vol_share.index = english

    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    fig, axes = plt.subplots(
        1, 2,
        figsize=(16, max(3, 0.45 * len(active) + 1.5)),
        sharey=True,
    )

    def _draw(ax, data, title):
        arr = data.values
        vmax = max(arr.max(), 1e-6)
        im = ax.imshow(arr, cmap="YlOrRd", vmin=0, vmax=vmax, aspect="auto")
        ax.set_xticks(range(12))
        ax.set_xticklabels(month_labels, fontsize=8)
        ax.set_yticks(range(len(data.index)))
        ax.set_yticklabels(data.index, fontsize=8)
        for i in range(arr.shape[0]):
            for j in range(arr.shape[1]):
                v = arr[i, j]
                if v < 0.005:
                    continue
                txt_color = "white" if v > vmax * 0.55 else "black"
                ax.text(j, i, f"{v * 100:.0f}", ha="center", va="center",
                        fontsize=7, color=txt_color)
        ax.set_title(title, fontsize=11)
        cbar = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
        cbar.formatter = PercentFormatter(1.0, decimals=0)
        cbar.update_ticks()

    _draw(axes[0], oi_share, "Open-Interest share")
    _draw(axes[1], vol_share, "Volume share")

    fig.suptitle(
        f"{exchange_label} — liquidity by delivery month "
        f"(% of each product's total over {bars['date'].min()} to {bars['date'].max()})",
        fontsize=12,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.95])

    if savepath:
        fig.savefig(savepath, dpi=130, bbox_inches="tight")
        print(f"  saved {savepath}")
    plt.close(fig)
    return fig


def render_all_exchanges(
    start_date: str,
    end_date: str,
    savedir: str,
):
    """Fetch and plot delivery-month liquidity figures for all 5 Chinese exchanges."""
    import os
    os.makedirs(savedir, exist_ok=True)

    for exchange, name_map in EXCHANGES.items():
        print(f"\n=== {exchange} ({len(name_map)} products) ===")
        t0 = time.time()
        bars = fetch_all_bars(
            start_date, end_date, varieties=tuple(name_map.keys())
        )
        print(f"  fetched {len(bars):,} bars in {time.time() - t0:.1f}s")
        if bars.empty:
            print(f"  [{exchange}] no bars returned, skipping")
            continue
        plot_delivery_month_shares(
            bars,
            name_map=name_map,
            exchange_label=exchange,
            savepath=os.path.join(savedir, f"{exchange}_delivery_month_shares.png"),
        )


if __name__ == "__main__":
    render_all_exchanges(
        start_date="20210102",
        end_date="20260511",
        savedir="liquidity_charts",
    )
