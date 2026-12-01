"""
Symbols API endpoints.
"""

from typing import Any, Dict, List, Optional

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class SymbolsMixin:
    """Mixin for Symbols API endpoints."""
    
    @track_api_call
    def get_symbols(
        self,
        product_symbol: str = "",
        product_type: Optional[str] = None,
        product_group: Optional[str] = None,
        symbol_index: Optional[int] = None,
        tenor_code: Optional[str] = None,
        tenor_frequency: Optional[List[str]] = None,
        tenor_month: Optional[str] = None,
        expired: Optional[bool] = None,
        disabled: bool = False,
        limit: Optional[int] = None,
        cursor: str = "",
        search: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Retrieve a list of symbols with various filtering options.
        
        Rate limit: 20/minute
        
        Args:
            product_symbol (str): Filter by product symbol
            product_type (str, optional): Filter by product type
            product_group (str, optional): Filter by product group
            symbol_index (int, optional): Filter by symbol index
            tenor_code (str, optional): Filter by tenor code
            tenor_frequency (list, optional): Filter by tenor frequency
            tenor_month (str, optional): Filter by tenor month
            expired (bool, optional): Include expired symbols
            disabled (bool): Include disabled symbols
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            search (str): Search string
            
        Returns:
            list: List of symbols
        """
        params = {
            "product_symbol": product_symbol,
            "disabled": disabled,
            "cursor": cursor,
            "search": search,
        }
        
        if product_type:
            params["product_type"] = product_type
        if product_group:
            params["product_group"] = product_group
        if symbol_index is not None:
            params["symbol_index"] = symbol_index
        if tenor_code:
            params["tenor_code"] = tenor_code
        if tenor_frequency:
            params["tenor_frequency"] = tenor_frequency
        if tenor_month:
            params["tenor_month"] = tenor_month
        if expired is not None:
            params["expired"] = expired
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/symbols", params=params, limit=limit)
    
    @track_api_call
    def get_symbol(self, symbol: str) -> Dict[str, Any]:
        """
        Fetch an existing symbol.
        
        Rate limit: 60/minute
        
        Args:
            symbol (str): Contract symbol
            
        Returns:
            dict: Symbol details
        """
        return self._get(f"/symbols/{symbol}")
    
    @track_api_call
    def get_rolling_symbol(self, symbol: str) -> Dict[str, Any]:
        """
        Fetch the contract symbol for the rolling symbol.
        
        Rate limit: 120/minute
        
        Args:
            symbol (str): Rolling symbol
            
        Returns:
            dict: Rolling symbol contract information
        """
        return self._get(f"/rolling-symbol/{symbol}")
