"""Interfaces every data source implements.

A data source is where prices come from (Sina, AKShare, Flux, Bloomberg, a
broker feed ...). It is separate from the venue, because one source can
cover many venues and one venue can be covered by many sources.

To add a source: create a module or subpackage in `tradelab/data/sources/`
with a class that implements one or both protocols below.
"""

from __future__ import annotations

from typing import Iterable, Protocol, runtime_checkable

import pandas as pd

from tradelab.instruments import Instrument

# Every bar source returns these columns, one row per day, oldest first.
BAR_COLUMNS = ["date", "open", "high", "low", "close", "volume", "hold", "settle"]


@runtime_checkable
class HistoricalBarSource(Protocol):
    """Daily bar history. Used for backtesting (through `tradelab.data.BarStore`)."""

    name: str  # short id, used for the cache folder, e.g. "sina"

    def get_bars(self, instrument: Instrument) -> pd.DataFrame | None:
        """All daily bars for `instrument` (columns: BAR_COLUMNS).

        Returns None if the instrument was never listed. Raises if the source
        couldn't give an answer, so failures are never mistaken for "no data".
        """


@runtime_checkable
class LiveQuoteSource(Protocol):
    """Latest quotes. Will drive paper trading (see `tradelab.engine`)."""

    name: str

    def get_quotes(self, instruments: Iterable[Instrument]) -> pd.DataFrame:
        """One row per instrument: symbol, time, last, bid, ask, volume, hold."""
