"""The engine runs a strategy against a market feed and a broker.

    MarketFeed ──bars──▶ Engine ──context──▶ Strategy
                           │                    │
                           ◀────order_target────┘
                           │
                           ▼
                         Broker ──fills──▶ positions, PnL

Backtesting and paper trading are the same loop with different parts:

| Mode           | MarketFeed                         | Broker          |
|----------------|------------------------------------|-----------------|
| Backtest       | replays cached history (BarStore)  | simulated       |
| Paper trading  | polls a LiveQuoteSource            | simulated       |
| Live (later)   | polls a LiveQuoteSource            | real connection |

Only the interface is defined so far; the loop itself is the next step on the
roadmap.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterator, Protocol

import pandas as pd


@dataclass(frozen=True)
class MarketEvent:
    time: datetime
    bars: pd.DataFrame  # one row per instrument that has a new bar at `time`


class MarketFeed(Protocol):
    def __iter__(self) -> Iterator[MarketEvent]:
        """Events in time order. A historical feed ends; a live feed waits for new data."""
