"""Chinese futures exchanges: DCE, ZCE, SHFE, INE, GFEX (commodities) and CFFEX (index and bond).

To add an exchange: add its products to products.EXCHANGES and its full name
to exchange.EXCHANGE_NAMES. It is registered automatically below.
"""

from tradelab.venues import register

from .calendar import CHINA_TZ, last_settled_day, trading_days
from .exchange import ChinaFuturesExchange
from .products import EXCHANGES, MONTH_CODES
from .symbols import candidate_symbols, delivery_month, parse_symbol

EXCHANGE_VENUES: dict[str, ChinaFuturesExchange] = {
    code: register(ChinaFuturesExchange(code, products)) for code, products in EXCHANGES.items()
}

__all__ = [
    "CHINA_TZ", "EXCHANGES", "EXCHANGE_VENUES", "MONTH_CODES",
    "ChinaFuturesExchange", "candidate_symbols", "delivery_month", "last_settled_day",
    "parse_symbol", "trading_days",
]
