"""
Trading API endpoints.
"""

from typing import Any, Dict, List, Optional

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class TradingMixin:
    """Mixin for Trading API endpoints."""
    
    @track_api_call
    def get_orders(
        self,
        start: Optional[str] = None,
        end: Optional[str] = None,
        order_state: Optional[List[str]] = None,
        order_type: Optional[str] = None,
        side: Optional[str] = None,
        symbol_type: Optional[str] = None,
        product_symbol: Optional[str] = None,
        user_id: Optional[str] = None,
        symbol: Optional[str] = None,
        search: str = "",
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        List of orders with executions.
        
        Args:
            start (str, optional): Start date/time
            end (str, optional): End date/time
            order_state (list, optional): Filter by order state
            order_type (str, optional): Filter by order type
            side (str, optional): Filter by side (BUY/SELL)
            symbol_type (str, optional): Filter by symbol type
            product_symbol (str, optional): Filter by product symbol
            user_id (str, optional): Filter by user ID
            symbol (str, optional): Filter by contract symbol
            search (str): Search string
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of orders
        """
        params = {
            "search": search,
            "cursor": cursor,
        }
        
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        if order_state:
            params["order_state"] = order_state
        if order_type:
            params["order_type"] = order_type
        if side:
            params["side"] = side
        if symbol_type:
            params["symbol_type"] = symbol_type
        if product_symbol:
            params["product_symbol"] = product_symbol
        if user_id:
            params["user_id"] = user_id
        if symbol:
            params["symbol"] = symbol
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/orders", params=params, limit=limit)
    
    @track_api_call
    def get_order(self, order_id: str) -> Dict[str, Any]:
        """
        Get an order by ID with associated executions.
        
        Args:
            order_id (str): Order ID
            
        Returns:
            dict: Order details with executions
        """
        return self._get(f"/orders/{order_id}")
    
    @track_api_call
    def get_executions(
        self,
        start: Optional[str] = None,
        end: Optional[str] = None,
        side: Optional[str] = None,
        symbol: Optional[str] = None,
        product_symbol: Optional[str] = None,
        search: str = "",
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        List of executions with filtering and pagination.
        
        Args:
            start (str, optional): Start date/time
            end (str, optional): End date/time
            side (str, optional): Filter by side (BUY/SELL)
            symbol (str, optional): Filter by contract symbol
            product_symbol (str, optional): Filter by product symbol
            search (str): Search string
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of executions
        """
        params = {
            "search": search,
            "cursor": cursor,
        }
        
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        if side:
            params["side"] = side
        if symbol:
            params["symbol"] = symbol
        if product_symbol:
            params["product_symbol"] = product_symbol
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/executions", params=params, limit=limit)
    
    @track_api_call
    def get_execution(self, execution_id: str) -> Dict[str, Any]:
        """
        Get execution by ID.
        
        Args:
            execution_id (str): Execution ID
            
        Returns:
            dict: Execution details
        """
        return self._get(f"/executions/{execution_id}")
