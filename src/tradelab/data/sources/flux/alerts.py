"""
Alerts API endpoints.
"""

from typing import Any, Dict, List

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class AlertsMixin:
    """Mixin for Alerts API endpoints."""
    
    @track_api_call
    def get_system_alert(self, level: str) -> Dict[str, Any]:
        """
        Get the latest active system alert for a given level.
        
        Rate limit: 60/minute
        
        Args:
            level (str): Alert level. Enum: "unspecified", "info", "warning", "error", "critical"
            
        Returns:
            dict: System alert details
        """
        return self._get(f"/system-alerts/{level}")
    
    @track_api_call
    def get_all_system_alerts(self) -> List[Dict[str, Any]]:
        """
        Get all active system alerts.
        
        Rate limit: 60/minute
        
        Returns:
            list: List of all active system alerts
        """
        return self._get("/system-alerts")
