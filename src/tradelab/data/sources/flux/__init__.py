"""
Flux API wrapper - Complete client for all Flux API endpoints.

This module provides a comprehensive Python wrapper for the Onyx Hub Flux API,
including endpoints for products, tickers, pricing, trading, and more.

Key Features:
    - Full coverage of 50+ API endpoints across 11 categories
    - Cursor-based pagination support for paginated endpoints
    - CSV streaming download support for large datasets
    - Loguru-based logging with timing and response metadata
    - Custom exception hierarchy for different error types
    - Decorator-based observability (timing, response dimensions)

Example:
    ```python
    from tradelab.data.sources.flux import FluxAPIClient
    
    # Initialize client (uses FLUX_API_KEY env var by default)
    client = FluxAPIClient()
    
    # Fetch products
    products = client.get_products(limit=10)
    
    # Get live tickers
    tickers = client.get_live_ticker("ebobz24")
    
    # Download OHLC data as CSV
    csv_data = client.get_historical_ohlc(
        "ebobz24M26", "1h", start="2024-01-01", as_csv=True
    )
    
    # Handle specific errors
    from tradelab.data.sources.flux.errors import AuthenticationError, RateLimitError
    try:
        data = client.get_user()
    except AuthenticationError:
        print("Invalid API key")
    except RateLimitError as e:
        print(f"Rate limited, retry after {e.retry_after} seconds")
    ```
"""

from .client import FluxAPIClient
from .base import BaseFluxClient
from .decorators import track_api_call
from .errors import (
    FluxAPIError,
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
    ValidationError,
    RateLimitError,
    ServerError,
    BadRequestError,
)

__version__ = "1.0.0"
__all__ = [
    "FluxAPIClient",
    "BaseFluxClient",
    "track_api_call",
    # Exceptions
    "FluxAPIError",
    "AuthenticationError",
    "AuthorizationError",
    "NotFoundError",
    "ValidationError",
    "RateLimitError",
    "ServerError",
    "BadRequestError",
]
