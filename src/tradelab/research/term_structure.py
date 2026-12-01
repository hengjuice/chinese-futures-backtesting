"""Term structure: which contracts are live each day, and rolling tenor panels.

All functions take the long bar table from `tradelab.data.load_bars`.
"""

from __future__ import annotations

from typing import Literal

import pandas as pd

from tradelab.venues.china import MONTH_CODES, parse_symbol

RankBy = Literal["expiry", "open_interest", "volume"]


def tradeable_contracts_by_day(bars: pd.DataFrame) -> dict[str, list[str]]:
    """{YYYY-MM-DD: [contract symbols]} for every date in `bars`."""
    return (
        bars.groupby(bars["date"].astype(str))["symbol"]
            .apply(lambda s: sorted(s.unique().tolist()))
            .to_dict()
    )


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
        bars: long-format daily bars from `tradelab.data.load_bars`.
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
    parsed = df["symbol"].map(parse_symbol)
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
    df["variety"] = df["symbol"].map(lambda s: parse_symbol(s)[0])
    df["hold"] = pd.to_numeric(df["hold"], errors="coerce").fillna(0)

    ranked = df.sort_values(["date", "variety", "hold"], ascending=[True, True, False])
    top = ranked.groupby(["date", "variety"], sort=False).head(top_n)
    daily = top.groupby(["date", "variety"])["hold"].sum().unstack("variety")
    daily.index = pd.to_datetime(daily.index)
    return daily.sort_index()
