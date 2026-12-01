from __future__ import annotations

from datetime import date, datetime

from tradelab.instruments import FutureContract
from tradelab.venues.base import Product, Venue

from . import calendar
from .symbols import candidate_symbols, delivery_month, parse_symbol

EXCHANGE_NAMES = {
    "DCE": "Dalian Commodity Exchange",
    "ZCE": "Zhengzhou Commodity Exchange",
    "SHFE": "Shanghai Futures Exchange",
    "INE": "Shanghai International Energy Exchange",
    "GFEX": "Guangzhou Futures Exchange",
    "CFFEX": "China Financial Futures Exchange",
}


class ChinaFuturesExchange(Venue):
    """One Chinese futures exchange. They all share symbols and the trading calendar."""

    timezone = calendar.CHINA_TZ
    _calendar: list[date] | None = None  # shared by all instances

    def __init__(self, code: str, products: dict[str, str]):
        self.code = code
        self.name = EXCHANGE_NAMES[code]
        self._products = {c: Product(code=c, name=n, venue=code) for c, n in products.items()}

    @property
    def products(self) -> dict[str, Product]:
        return self._products

    def instrument(self, symbol: str) -> FutureContract:
        product, _ = parse_symbol(symbol)
        if product not in self._products:
            raise KeyError(f"{symbol!r}: product {product!r} isn't listed on {self.code}")
        year, month = delivery_month(symbol)
        return FutureContract(symbol=symbol, venue=self.code, product=product,
                              delivery_year=year, delivery_month=month)

    def candidate_instruments(self, product: str, start: date, end: date) -> list[FutureContract]:
        if product not in self._products:
            raise KeyError(f"product {product!r} isn't listed on {self.code}")
        return [self.instrument(s) for s in candidate_symbols(product, start, end)]

    def trading_days(self) -> list[date]:
        if ChinaFuturesExchange._calendar is None:
            ChinaFuturesExchange._calendar = calendar.trading_days()
        return ChinaFuturesExchange._calendar

    def last_settled_day(self, now: datetime | None = None) -> date:
        return calendar.last_settled_day(self.trading_days(), now)
