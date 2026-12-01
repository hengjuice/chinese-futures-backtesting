"""Where instruments trade.

A Venue knows its products, how its symbols work, and its trading calendar.
It does not download data; that's the job of `tradelab.data.sources`.

To add a venue (or a group of venues that share rules, like the Chinese
futures exchanges):

1. create a subpackage under `tradelab/venues/`,
2. subclass Venue and implement the abstract methods,
3. register each instance with `tradelab.venues.register()` in the
   subpackage's `__init__.py`, and import that subpackage in
   `tradelab/venues/__init__.py`.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, datetime
from zoneinfo import ZoneInfo

from tradelab.instruments import AssetClass, Instrument


@dataclass(frozen=True)
class Product:
    """A tradeable product, e.g. soybean meal futures on DCE."""

    code: str   # e.g. "M"
    name: str   # e.g. "Soybean Meal"
    venue: str  # e.g. "DCE"
    asset_class: AssetClass = AssetClass.FUTURE


class Venue(ABC):
    code: str
    name: str
    timezone: ZoneInfo

    @property
    @abstractmethod
    def products(self) -> dict[str, Product]:
        """Product code -> Product."""

    @abstractmethod
    def instrument(self, symbol: str) -> Instrument:
        """Build the instrument for one of this venue's symbols."""

    @abstractmethod
    def candidate_instruments(self, product: str, start: date, end: date) -> list[Instrument]:
        """Every instrument of `product` that could have traded in [start, end].

        May include ones that never listed; data sources report those as
        "not listed".
        """

    @abstractmethod
    def trading_days(self) -> list[date]:
        """All trading days, oldest first."""

    @abstractmethod
    def last_settled_day(self, now: datetime | None = None) -> date:
        """The most recent trading day whose daily bar is final."""

    def __repr__(self) -> str:
        return f"<{type(self).__name__} {self.code}: {len(self.products)} products>"
