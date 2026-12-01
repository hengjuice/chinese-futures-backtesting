"""
Trade Insights API endpoints.
"""

from typing import Any, Dict, List, Optional

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class TradeInsightsMixin:
    """Mixin for Trade Insights API endpoints (COT, CFTC, The Officials)."""
    
    # Swap COT endpoints
    
    @track_api_call
    def get_cot_timeseries(
        self,
        contract_symbol: str,
        start: Optional[str] = None,
        end: Optional[str] = None,
        disaggregated: bool = False,
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Get Swap COT [Detailed] timeseries for a contract.
        
        Rate limit: 20/minute
        
        Args:
            contract_symbol (str): Contract symbol
            start (str, optional): Start date
            end (str, optional): End date
            disaggregated (bool): Include disaggregated data
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: COT timeseries data
        """
        params = {
            "disaggregated": disaggregated,
            "cursor": cursor,
        }
        
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        if limit:
            params["limit"] = limit
        
        return self._get_paginated(f"/cot/timeseries/{contract_symbol}", params=params, limit=limit)
    
    @track_api_call
    def get_cot(self, contract_symbol: str, disaggregated: bool = False) -> Dict[str, Any]:
        """
        Get Swap COT [Detailed] for a contract (latest available data).
        
        Rate limit: 60/minute
        
        Args:
            contract_symbol (str): Contract symbol
            disaggregated (bool): Include disaggregated data
            
        Returns:
            dict: Latest COT data
        """
        params = {
            "disaggregated": disaggregated,
        }
        
        return self._get(f"/cot/{contract_symbol}", params=params)
    
    # CFTC-Style COT endpoints
    
    @track_api_call
    def get_cftc(
        self,
        product_symbol: str,
        report_type: Optional[str] = None,
        start: Optional[str] = None,
        end: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Get Swap COT [CFTC-Style] data aggregated into CFTC report sections.
        
        Rate limit: 20/minute
        
        Args:
            product_symbol (str): Product symbol
            report_type (str, optional): Filter by report type
            start (str, optional): Start date
            end (str, optional): End date
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: CFTC-style COT data
        """
        params = {
            "cursor": cursor,
        }
        
        if report_type:
            params["report_type"] = report_type
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        if limit:
            params["limit"] = limit
        
        return self._get_paginated(f"/cftc/{product_symbol}", params=params, limit=limit)
    
    # The Officials endpoints
    
    @track_api_call
    def get_the_officials_metadata(
        self,
        product_symbol: Optional[str] = None,
        product_type: Optional[str] = None,
        contract_symbol: Optional[str] = None,
        tenor_code: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Get The Officials product metadata.
        
        Rate limit: 20/minute
        
        Args:
            product_symbol (str, optional): Filter by product symbol
            product_type (str, optional): Filter by product type
            contract_symbol (str, optional): Filter by contract symbol
            tenor_code (str, optional): Filter by tenor code
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: The Officials metadata
        """
        params = {
            "cursor": cursor,
        }
        
        if product_symbol:
            params["product_symbol"] = product_symbol
        if product_type:
            params["product_type"] = product_type
        if contract_symbol:
            params["contract_symbol"] = contract_symbol
        if tenor_code:
            params["tenor_code"] = tenor_code
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/the-officials/metadata", params=params, limit=limit)
    
    @track_api_call
    def get_the_officials_timeseries(
        self,
        contract_symbol: Optional[str] = None,
        product_symbol: Optional[str] = None,
        rolling_symbol: Optional[str] = None,
        snapshot_period: Optional[str] = None,
        start: Optional[str] = None,
        end: Optional[str] = None,
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Get The Officials timeseries data.
        
        Rate limit: 20/minute
        
        Args:
            contract_symbol (str, optional): Filter by contract symbol
            product_symbol (str, optional): Filter by product symbol
            rolling_symbol (str, optional): Filter by rolling symbol
            snapshot_period (str, optional): Filter by snapshot period
            start (str, optional): Start date
            end (str, optional): End date
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: The Officials timeseries data
        """
        params = {
            "cursor": cursor,
        }
        
        if contract_symbol:
            params["contract_symbol"] = contract_symbol
        if product_symbol:
            params["product_symbol"] = product_symbol
        if rolling_symbol:
            params["rolling_symbol"] = rolling_symbol
        if snapshot_period:
            params["snapshot_period"] = snapshot_period
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/the-officials/timeseries", params=params, limit=limit)
