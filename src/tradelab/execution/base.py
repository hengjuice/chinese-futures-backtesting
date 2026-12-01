"""Orders, fills and the broker interface.

A Broker turns orders into fills and tracks positions. Backtests and paper
trading will both use a simulated broker (fills at modelled prices, with
fees and slippage). A real broker connection would be another Broker.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from tradelab.instruments import Instrument


@dataclass(frozen=True)
class Order:
    instrument: Instrument
    lots: int  # signed: positive buys, negative sells
    created: datetime


@dataclass(frozen=True)
class Fill:
    order: Order
    lots: int
    price: float
    fee: float
    time: datetime


class Broker(Protocol):
    def submit(self, order: Order) -> None:
        """Queue an order. Fills arrive later, when the market lets them happen."""

    def fills(self) -> list[Fill]:
        """Fills since the last call."""

    def positions(self) -> dict[str, int]:
        """Instrument key -> lots held."""
