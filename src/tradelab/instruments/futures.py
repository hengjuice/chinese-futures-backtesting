from __future__ import annotations

from dataclasses import dataclass

from .base import AssetClass, Instrument


@dataclass(frozen=True)
class FutureContract(Instrument):
    """One dated futures contract, e.g. soybean meal May 2025 ("M2505" on DCE).

    Contract specs (multiplier, tick size, fees, margin, price limits) will be
    added here when the cost model needs them.
    """

    product: str         # product code, e.g. "M"
    delivery_year: int
    delivery_month: int

    asset_class = AssetClass.FUTURE

    @property
    def delivery(self) -> tuple[int, int]:
        return self.delivery_year, self.delivery_month
