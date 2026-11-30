"""
Pricing API endpoints.
"""

from typing import Any, Dict, List, Optional

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class PricingMixin:
    """Mixin for Pricing API endpoints."""
    
    @track_api_call
    def get_future_swap_settlements(self) -> List[Dict[str, Any]]:
        """
        Get all swap settlements for future swaps (AKA 1st line) for all products.
        
        Rate limit: 20/minute
        
        Returns:
            list: List of swap settlements
        """
        return self._get("/pricing/future-swap-settlements")
    
    @track_api_call
    def get_future_swap_settlement(self, swap_symbol: str) -> List[Dict[str, Any]]:
        """
        Get settlements for a future swap product (AKA 1st line).
        
        Rate limit: 20/minute
        
        Args:
            swap_symbol (str): Future swap product symbol
            
        Returns:
            list: List of settlement data for the product
        """
        return self._get(f"/pricing/future-swap-settlements/{swap_symbol}")
    
    @track_api_call
    def get_swap_accrued(
        self,
        product_group: Optional[str] = None,
        search: str = "",
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Get all swaps accrued prices.
        
        Rate limit: 20/minute
        
        Args:
            product_group (str, optional): Filter by product group
            search (str): Search string
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of swap accrued prices
        """
        params = {
            "search": search,
            "cursor": cursor,
        }
        
        if product_group:
            params["product_group"] = product_group
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/pricing/swap-accrued", params=params, limit=limit)
