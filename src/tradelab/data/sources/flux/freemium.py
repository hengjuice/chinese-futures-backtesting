"""
Freemium API endpoints.
"""

from typing import Any, Dict, List, Optional

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class FreemiumMixin:
    """Mixin for Freemium API endpoints."""
    
    @track_api_call
    def get_freemium_categories(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get freemium categories.
        
        Rate limit: 60/minute
        
        Args:
            category (str, optional): Filter by specific category
            
        Returns:
            list: List of freemium categories with data
        """
        params = {}
        
        if category:
            params["category"] = category
        
        return self._get("/freemium-categories", params=params)
    
    @track_api_call
    def get_freemium_tickers_meta(self, product_symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get freemium chart tickers metadata.
        
        Rate limit: 60/minute
        
        Args:
            product_symbol (str, optional): Filter by product symbol
            
        Returns:
            list: List of freemium ticker metadata
        """
        params = {}
        
        if product_symbol:
            params["product_symbol"] = product_symbol
        
        return self._get("/freemium-tickers-meta", params=params)
    
    @track_api_call
    def get_freemium_snapshots_meta(self, product_symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get freemium snapshots metadata.
        
        Rate limit: 60/minute
        
        Args:
            product_symbol (str, optional): Filter by product symbol
            
        Returns:
            list: List of freemium snapshots metadata
        """
        params = {}
        
        if product_symbol:
            params["product_symbol"] = product_symbol
        
        return self._get("/freemium-snapshots-meta", params=params)
    
    @track_api_call
    def get_freemium_charts_meta(self, search: str = "") -> List[Dict[str, Any]]:
        """
        Get freemium charts metadata.
        
        Rate limit: 60/minute
        
        Args:
            search (str): Search string
            
        Returns:
            list: List of freemium charts metadata
        """
        params = {
            "search": search,
        }
        
        return self._get("/freemium-charts-meta", params=params)
    
    @track_api_call
    def get_freemium_tickers(self, product_symbol: Optional[str] = None) -> Dict[str, List[Any]]:
        """
        Get freemium tickers data.
        
        Rate limit: 20/minute
        
        Args:
            product_symbol (str, optional): Filter by product symbol
            
        Returns:
            dict: Freemium tickers data
        """
        params = {}
        
        if product_symbol:
            params["product_symbol"] = product_symbol
        
        return self._get("/freemium-tickers", params=params)
    
    @track_api_call
    def get_freemium_snapshots(
        self,
        snapshot_date: str,
        snapshot_period: str,
        product_symbol: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get freemium snapshots data.
        
        Rate limit: 20/minute
        
        Args:
            snapshot_date (str): Snapshot date (YYYY-MM-DD)
            snapshot_period (str): Snapshot period. Enum: "unspecified", "singapore_1630", "london_1630", "london_1930"
            product_symbol (str, optional): Filter by product symbol
            
        Returns:
            list: Freemium snapshots data
        """
        params = {
            "snapshot_date": snapshot_date,
            "snapshot_period": snapshot_period,
        }
        
        if product_symbol:
            params["product_symbol"] = product_symbol
        
        return self._get("/freemium-snapshots", params=params)
    
    @track_api_call
    def get_freemium_chart_tickers(
        self,
        contract_symbol: str,
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Get freemium chart tickers data.
        
        Rate limit: 20/minute
        
        Args:
            contract_symbol (str): Contract symbol
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: Chart ticker data
        """
        params = {
            "contract_symbol": contract_symbol,
            "cursor": cursor,
        }
        
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/freemium-chart-tickers", params=params, limit=limit)
