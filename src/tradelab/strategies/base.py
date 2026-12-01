"""The strategy interface.

A strategy only decides what positions it wants. It never fetches data or
places orders itself: the engine hands it a context with data and an order
method. That's what lets the same strategy run unchanged in a backtest and
in paper trading.

To add a strategy:

1. create a module in `tradelab/strategies/`, e.g. `carry.py`,
2. subclass Strategy, set `name` and `products`, implement `on_bar`,
3. decorate the class with `@register_strategy`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import ClassVar, Protocol

import pandas as pd


class StrategyContext(Protocol):
    """What the engine gives a strategy on every bar."""

    @property
    def today(self) -> date:
        """The date of the bar being processed."""

    def history(self, lookback: int | None = None) -> pd.DataFrame:
        """Bars up to and including today, for the strategy's products.

        Never includes the future, in backtests or live.
        """

    def position(self, symbol: str) -> int:
        """Current position in lots (negative = short)."""

    def order_target(self, symbol: str, lots: int) -> None:
        """Ask to hold `lots` of `symbol`. The engine works out the order."""


class Strategy(ABC):
    name: ClassVar[str]
    products: ClassVar[tuple[str, ...]]  # product codes it trades, e.g. ("I", "M")

    def on_start(self, ctx: StrategyContext) -> None:
        """Called once before the first bar."""

    @abstractmethod
    def on_bar(self, ctx: StrategyContext) -> None:
        """Called once per trading day, after that day's bar is final."""

    def on_end(self, ctx: StrategyContext) -> None:
        """Called once after the last bar."""
