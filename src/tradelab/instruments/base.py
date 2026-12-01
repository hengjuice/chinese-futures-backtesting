"""What can be traded.

An Instrument is one tradeable thing on one venue. Each asset class is a
subclass. To add a new kind of instrument (options, spot, spreads, ...):

1. add a module here with a frozen dataclass subclassing Instrument,
2. set its `asset_class`,
3. teach the venues that list it to build it in `Venue.instrument()`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar


class AssetClass(StrEnum):
    FUTURE = "future"
    OPTION = "option"
    SPOT = "spot"
    INDEX = "index"


@dataclass(frozen=True)
class Instrument:
    symbol: str  # the venue's own symbol, e.g. "M2505"
    venue: str   # venue code, e.g. "DCE"

    asset_class: ClassVar[AssetClass]

    @property
    def key(self) -> str:
        """Globally unique id, e.g. "DCE:M2505"."""
        return f"{self.venue}:{self.symbol}"
