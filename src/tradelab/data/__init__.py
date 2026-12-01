"""Market data: sources (where data comes from) and the local bar cache.

    from tradelab.data import load_bars

    bars = load_bars(["I", "M"], "2025-01-01", "2025-01-31")
    print(bars.attrs["fetch_report"].summary())
"""

from __future__ import annotations

from datetime import date
from typing import Iterable

import pandas as pd

from tradelab.venues import find_product, get_venue

from .sources.base import BAR_COLUMNS, HistoricalBarSource, LiveQuoteSource
from .sources.sina import SinaClient, SinaError
from .store import BarStore, FetchReport, IncompleteDataError


def load_bars(
    products: Iterable[str],
    start: str | date,
    end: str | date,
    *,
    source: HistoricalBarSource | None = None,
    refresh: bool = False,
    strict: bool = True,
    max_workers: int = 4,
) -> pd.DataFrame:
    """Daily bars for every contract of `products` that traded in [start, end].

    Products are codes like "M" or "I", looked up across all venues. Bars come
    from the local cache; only new or still-live contracts are downloaded from
    `source` (Sina by default). Columns: date, symbol, open, high, low, close,
    volume, hold (open interest), settle.

    Raises IncompleteDataError if any download fails, unless `strict=False`.
    The download report is in `bars.attrs["fetch_report"]`.
    """
    start, end = pd.to_datetime(start).date(), pd.to_datetime(end).date()
    instruments = []
    for code in products:
        venue = get_venue(find_product(code).venue)
        instruments += venue.candidate_instruments(code, start, end)

    store = BarStore(source or SinaClient(), max_workers=max_workers)
    bars, report = store.load(instruments, start, end, refresh=refresh, strict=strict)
    bars.attrs["fetch_report"] = report
    return bars


__all__ = [
    "BAR_COLUMNS", "BarStore", "FetchReport", "HistoricalBarSource", "IncompleteDataError",
    "LiveQuoteSource", "SinaClient", "SinaError", "load_bars",
]
