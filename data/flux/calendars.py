"""
Calendars API endpoints.
"""

from typing import Any, Dict, List, Optional

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class CalendarsMixin:
    """Mixin for Calendars API endpoints."""
    
    @track_api_call
    def get_business_days(
        self,
        calendar: str,
        start: Optional[str] = None,
        end: Optional[str] = None,
    ) -> List[str]:
        """
        List of business days for a given calendar between two dates.
        
        Rate limit: 60/minute
        
        Args:
            calendar (str): Calendar name. Enum: "default", "argus-europe", "argus-lpg-asia",
                "argus-lpg-uk", "baltic-lpg", "cme", "ice", "opis-us", "platts-asia",
                "platts-europe", "platts-us", "argus-eu", "cme-nymex", "platts-eu"
            start (str, optional): Start date (YYYY-MM-DD)
            end (str, optional): End date (YYYY-MM-DD)
            
        Returns:
            list: List of business days as date strings
        """
        params = {}
        
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        
        return self._get(f"/business-days/{calendar}", params=params)
    
    @track_api_call
    def get_business_days_all(
        self,
        start: Optional[str] = None,
        end: Optional[str] = None,
    ) -> List[str]:
        """
        List of business days for all calendars between two dates.
        
        This endpoint only supports CSV format.
        
        Rate limit: 60/minute
        
        Args:
            start (str, optional): Start date (YYYY-MM-DD)
            end (str, optional): End date (YYYY-MM-DD)
            
        Returns:
            list: List of business days across all calendars
        """
        params = {}
        
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        
        # This endpoint supports CSV format; for now returning JSON
        return self._get("/business-days", params=params)
