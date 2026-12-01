"""
Main Flux API client combining all endpoint categories.
"""

from typing import Optional

from loguru import logger

from .base import BaseFluxClient
from .products import ProductsMixin
from .calendars import CalendarsMixin
from .pricing import PricingMixin
from .tickers import TickersMixin
from .user import UserMixin
from .snapshots import SnapshotsMixin
from .trading import TradingMixin
from .trade_insights import TradeInsightsMixin
from .symbols import SymbolsMixin
from .content import ContentMixin
from .freemium import FreemiumMixin
from .alerts import AlertsMixin


class FluxAPIClient(
    BaseFluxClient,
    ProductsMixin,
    CalendarsMixin,
    PricingMixin,
    TickersMixin,
    UserMixin,
    SnapshotsMixin,
    TradingMixin,
    TradeInsightsMixin,
    SymbolsMixin,
    ContentMixin,
    FreemiumMixin,
    AlertsMixin,
):
    """
    Complete Flux API client with all endpoint categories.
    
    Combines endpoints across:
    - Products: Product, contracts, tenors
    - Calendars: Business days
    - Pricing: Swap settlements, accrued prices
    - Tickers: Live tickers, OHLC data, formula tickers
    - User: User data, settings, dashboards, shared dashboards
    - Snapshots: Snapshot timeseries, cross-section, prices
    - Trading: Orders, executions
    - Trade Insights: COT, CFTC, The Officials
    - Symbols: Symbols, rolling symbols
    - Content: News, YouTube, media
    - Freemium: Freemium data access
    - Alerts: System alerts
    
    Example:
        ```python
        # Initialize client
        client = FluxAPIClient(api_key="your-api-key")
        
        # OR use environment variable
        client = FluxAPIClient()  # Reads from FLUX_API_KEY env var
        
        # Use any endpoint method
        products = client.get_products(limit=10)
        tickers = client.get_live_ticker("ebobz24")
        user = client.get_user()
        
        # Context manager support
        with FluxAPIClient() as client:
            data = client.get_products()
        ```
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the Flux API client.
        
        Args:
            api_key (str, optional): API key for authentication.
                If not provided, loads from FLUX_API_KEY environment variable.
                
        Raises:
            ValueError: If API key is not provided and FLUX_API_KEY env var is not set.
        """
        super().__init__(api_key)
        logger.info("FluxAPIClient initialized with all endpoint categories")
