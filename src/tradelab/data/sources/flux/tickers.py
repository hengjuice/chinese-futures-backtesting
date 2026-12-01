"""
Tickers API endpoints.
"""

from io import StringIO
from typing import Any, Dict, List, Literal, Optional

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class TickersMixin:
    """Mixin for Tickers API endpoints."""
    
    @track_api_call
    def get_live_tickers(self, product_id_or_symbol: str) -> List[Dict[str, Any]]:
        """
        Get live pricing data for all products in a product.
        
        Rate limit: 60/minute
        
        Args:
            product_id_or_symbol (str): Product ID or symbol
            
        Returns:
            list: List of live ticker data
        """
        return self._get(f"/tickers/live/{product_id_or_symbol}")
    
    @track_api_call
    def get_historical_ohlc(
        self,
        contract_symbol: str,
        period: Literal["1s", "1m", "1h", "1d"],
        start: Optional[str] = None,
        end: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: str = "",
        as_csv: bool = False,
    ) -> List[Dict[str, Any]] | StringIO:
        """
        Fetch historical OHLC pricing data for a contract.
        
        This endpoint supports both JSON (default) and CSV format.
        To download as CSV in a streaming fashion, set as_csv=True and provide a start date.
        
        Rate limit: 20/minute
        
        Args:
            contract_symbol (str): Contract ID or symbol
            period (Literal["1s", "1m", "1h", "1d"]): Aggregation period
            start (str, optional): Start datetime (ISO 8601)
            end (str, optional): End datetime (ISO 8601)
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            as_csv (bool): Return CSV format instead of JSON
            
        Returns:
            list | StringIO: OHLC data or CSV StringIO object
        """
        if as_csv:
            params = {}
            if start:
                params["start"] = start
            if end:
                params["end"] = end
            return self._get_csv(f"/tickers/ohlc/{contract_symbol}/{period}", params=params)
        else:
            params = {}
            
            if start:
                params["start"] = start
            if end:
                params["end"] = end
            if cursor:
                params["cursor"] = cursor
            if limit is not None:
                params["limit"] = limit
                return self._get(f"/tickers/ohlc/{contract_symbol}/{period}", params=params)
            
            # If no explicit page limit is set, fetch all pages via cursor-based pagination.
            return self._get_paginated(f"/tickers/ohlc/{contract_symbol}/{period}", params=params)
    
    @track_api_call
    def get_historical_chart(
        self,
        contract_symbol: str,
        period: str,
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Fetch historical OHLC pricing data for a contract, suitable for charting purposes.
        
        Rate limit: 60/minute
        
        Args:
            contract_symbol (str): Contract ID or symbol
            period (str): Aggregation period. Enum: "1s", "1m", "1h", "1d"
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: Chart data
        """
        params = {
            "cursor": cursor,
        }
        
        if limit:
            params["limit"] = limit
        
        return self._get(f"/tickers/charts/{contract_symbol}/{period}", params=params)
    
    @track_api_call
    def get_formula_tickers(
        self,
        formula: str,
        start: Optional[str] = None,
        end: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Fetch historical OHLC pricing data for the provided formula.
        
        Example formula: (({contract_symbol1}+{contract_symbol2})/2)
        Max contracts allowed: 10
        
        Rate limit: 60/minute
        
        Args:
            formula (str): Formula string to calculate OHLC
            start (str, optional): Start datetime (ISO 8601)
            end (str, optional): End datetime (ISO 8601)
            
        Returns:
            list: OHLC data calculated from formula
        """
        params = {
            "formula": formula,
        }
        
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        
        return self._get("/tickers/formula", params=params)
    
    @track_api_call
    def get_otc_orderbook_tops(self, product_symbol: str) -> List[Dict[str, Any]]:
        """
        Get live OTC orderbook tops for a product.
        
        Rate limit: 60/minute
        
        Args:
            product_symbol (str): Product symbol
            
        Returns:
            list: OTC orderbook tops data
        """
        return self._get(f"/otc-order-book-tops/{product_symbol}")
