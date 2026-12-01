"""Chinese futures data: universe, trading calendar, and cached daily bars from Sina.

    from data.futures import BarStore

    bars, report = BarStore().load_products(["M", "I"], "2024-01-01", "2024-12-31")
"""

from .calendar import last_settled_day, trading_days
from .sina import SinaClient, SinaError
from .store import BarStore, FetchReport, IncompleteDataError
from .universe import (
    ALL_PRODUCTS,
    EXCHANGES,
    MONTH_CODES,
    candidate_symbols,
    delivery_month,
    parse_symbol,
)

__all__ = [
    "ALL_PRODUCTS", "BarStore", "EXCHANGES", "FetchReport", "IncompleteDataError",
    "MONTH_CODES", "SinaClient", "SinaError", "candidate_symbols", "delivery_month",
    "last_settled_day", "parse_symbol", "trading_days",
]
