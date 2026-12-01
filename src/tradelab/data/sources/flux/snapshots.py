"""
Snapshots API endpoints.
"""

from io import StringIO
from typing import Any, Dict, List, Optional

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class SnapshotsMixin:
    """Mixin for Snapshots API endpoints."""
    
    @track_api_call
    def get_snapshot_timeseries(
        self,
        contract_symbol: str,
        snapshot_period: Optional[str] = None,
        start: Optional[str] = None,
        end: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: str = "",
        as_csv: bool = False,
    ) -> List[Dict[str, Any]] | StringIO:
        """
        Get snapshot price timeseries for a contract.
        
        Rate limit: 20/minute
        
        Args:
            contract_symbol (str): Contract symbol
            snapshot_period (str, optional): Snapshot period. Enum: "singapore_1630", "london_1630", "london_1930"
            start (str, optional): Start date (YYYY-MM-DD)
            end (str, optional): End date (YYYY-MM-DD)
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            as_csv (bool): Return CSV format instead of JSON
            
        Returns:
            list | StringIO: Snapshot timeseries or CSV StringIO
        """
        if as_csv:
            params = {}
            if start:
                params["start"] = start
            if end:
                params["end"] = end
            return self._get_csv(f"/snapshots/timeseries/{contract_symbol}", params=params)
        else:
            params = {
                "cursor": cursor,
            }
            
            if snapshot_period:
                params["snapshot_period"] = snapshot_period
            if start:
                params["start"] = start
            if end:
                params["end"] = end
            if limit:
                params["limit"] = limit
            
            return self._get_paginated(f"/snapshots/timeseries/{contract_symbol}", params=params, limit=limit)
    
    @track_api_call
    def get_snapshot_cross_section(
        self,
        snapshot_period: str,
        snapshot_date: str,
        product_symbols: str,
        delta: Optional[int] = None,
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Get snapshot cross-section for a list of products.
        
        Rate limit: 20/minute
        
        Args:
            snapshot_period (str): Snapshot period. Enum: "unspecified", "singapore_1630", "london_1630", "london_1930"
            snapshot_date (str): Snapshot date (YYYY-MM-DD)
            product_symbols (str): Max 50 product symbols (comma-separated)
            delta (int, optional): Number of days to calculate delta from
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: Cross-section snapshot data
        """
        params = {
            "snapshot_period": snapshot_period,
            "snapshot_date": snapshot_date,
            "product_symbols": product_symbols,
            "cursor": cursor,
        }
        
        if delta is not None:
            params["delta"] = delta
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/snapshots/cross-section", params=params, limit=limit)
    
    @track_api_call
    def get_snapshot_price(
        self,
        symbol: str,
        snapshot_period: str,
        snapshot_date: str,
    ) -> Dict[str, Any]:
        """
        Get snapshot price for a contract on a specific date.
        
        Args:
            symbol (str): Symbol
            snapshot_period (str): Snapshot period. Enum: "unspecified", "singapore_1630", "london_1630", "london_1930"
            snapshot_date (str): Snapshot date (YYYY-MM-DD)
            
        Returns:
            dict: Snapshot price data
        """
        params = {
            "symbol": symbol,
            "snapshot_period": snapshot_period,
            "snapshot_date": snapshot_date,
        }
        
        return self._get("/snapshots/symbol", params=params)
