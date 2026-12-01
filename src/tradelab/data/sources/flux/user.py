"""
User API endpoints.
"""

from typing import Any, Dict, List, Optional

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class UserMixin:
    """Mixin for User API endpoints."""
    
    @track_api_call
    def get_user(self) -> Dict[str, Any]:
        """
        Fetch the authenticated user data.
        
        Rate limit: 60/minute
        
        Returns:
            dict: User information including products, settings, limits
        """
        return self._get("/user")
    
    @track_api_call
    def refresh_api_token(self) -> Dict[str, str]:
        """
        Refresh API token. Makes the existing API token invalid and generates a new one.
        
        Rate limit: 60/minute
        
        Returns:
            dict: Contains new api_token
        """
        return self._post("/user/refresh_token")
    
    @track_api_call
    def get_user_products(
        self,
        product_type: Optional[str] = None,
        product_group: Optional[str] = None,
        calendar_type: Optional[str] = None,
        tenor_frequency: Optional[str] = None,
        pricing_type: Optional[str] = None,
        search: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Fetch the list of products the user has access to.
        
        Rate limit: 20/minute
        
        Args:
            product_type (str, optional): Filter by product type
            product_group (str, optional): Filter by product group
            calendar_type (str, optional): Filter by calendar type
            tenor_frequency (str, optional): Filter by tenor frequency
            pricing_type (str, optional): Filter by pricing type
            search (str): Search string
            
        Returns:
            list: List of accessible products
        """
        params = {
            "search": search,
        }
        
        if product_type:
            params["product_type"] = product_type
        if product_group:
            params["product_group"] = product_group
        if calendar_type:
            params["calendar_type"] = calendar_type
        if tenor_frequency:
            params["tenor_frequency"] = tenor_frequency
        if pricing_type:
            params["pricing_type"] = pricing_type
        
        return self._get("/user/products", params=params)
    
    @track_api_call
    def get_user_settings(self) -> Dict[str, Any]:
        """
        Get user settings.
        
        Rate limit: 60/minute
        
        Returns:
            dict: User settings including dashboard, widgets, ocl_trading
        """
        return self._get("/user/settings")
    
    @track_api_call
    def update_user_settings(
        self,
        dashboard: Optional[Dict[str, Any]] = None,
        widgets: Optional[Dict[str, Any]] = None,
        ocl_trading: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Update user settings.
        
        Rate limit: 60/minute
        
        Args:
            dashboard (dict, optional): Dashboard settings
            widgets (dict, optional): Widgets settings
            ocl_trading (dict, optional): OCL trading settings
            
        Returns:
            dict: Updated settings
        """
        body = {
            "dashboard": dashboard or {},
            "widgets": widgets or {},
            "ocl_trading": ocl_trading or {},
        }
        
        return self._patch("/user/settings", json=body)
    
    @track_api_call
    def get_user_research_reports(self) -> List[Dict[str, Any]]:
        """
        Fetch the list of research reports the user has access to.
        
        Rate limit: 60/minute
        
        Returns:
            list: List of research reports by category
        """
        return self._get("/user/research-reports")
    
    # Dashboard endpoints
    
    @track_api_call
    def get_dashboards(
        self,
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Fetch the authenticated user's dashboards.
        
        Rate limit: 20/minute
        
        Args:
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of user dashboards
        """
        params = {
            "cursor": cursor,
        }
        
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/dashboards", params=params, limit=limit)
    
    @track_api_call
    def get_dashboard(self, dashboard_id: int) -> Dict[str, Any]:
        """
        Fetch a user dashboard by dashboard ID.
        
        Rate limit: 60/minute
        
        Args:
            dashboard_id (int): Dashboard ID
            
        Returns:
            dict: Dashboard details
        """
        return self._get(f"/dashboards/{dashboard_id}")
    
    @track_api_call
    def create_dashboard(
        self,
        name: str,
        json: Dict[str, Any],
        websocket_uid: str = "",
    ) -> Dict[str, Any]:
        """
        Create a new user dashboard.
        
        Rate limit: 60/minute
        
        Args:
            name (str): Dashboard name
            json (dict): Dashboard JSON data
            websocket_uid (str): Websocket UID (optional)
            
        Returns:
            dict: Created dashboard
        """
        body = {
            "name": name,
            "json": json,
            "websocket_uid": websocket_uid,
        }
        
        return self._post("/dashboards", json=body)
    
    @track_api_call
    def update_dashboard(
        self,
        dashboard_id: int,
        name: str,
        json: Dict[str, Any],
        websocket_uid: str = "",
    ) -> Dict[str, Any]:
        """
        Update a user dashboard by ID.
        
        Rate limit: 300/minute
        
        Args:
            dashboard_id (int): Dashboard ID
            name (str): Dashboard name
            json (dict): Dashboard JSON data
            websocket_uid (str): Websocket UID (optional)
            
        Returns:
            dict: Updated dashboard
        """
        body = {
            "name": name,
            "json": json,
            "websocket_uid": websocket_uid,
        }
        
        return self._patch(f"/dashboards/{dashboard_id}", json=body)
    
    @track_api_call
    def delete_dashboard(self, dashboard_id: int) -> None:
        """
        Delete a user dashboard by ID.
        
        Rate limit: 60/minute
        
        Args:
            dashboard_id (int): Dashboard ID
            
        Returns:
            None
        """
        return self._delete(f"/dashboards/{dashboard_id}")
    
    # Shared Dashboard endpoints
    
    @track_api_call
    def get_shared_dashboards(
        self,
        is_accepted: bool = False,
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Get shared dashboards.
        
        Rate limit: 20/minute
        
        Args:
            is_accepted (bool): Filter by acceptance status
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of shared dashboards
        """
        params = {
            "is_accepted": is_accepted,
            "cursor": cursor,
        }
        
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/shared-dashboards", params=params, limit=limit)
    
    @track_api_call
    def get_shared_dashboard(self, shared_dashboard_id: int) -> Dict[str, Any]:
        """
        Get a shared dashboard by ID.
        
        Rate limit: 20/minute
        
        Args:
            shared_dashboard_id (int): Shared dashboard ID
            
        Returns:
            dict: Shared dashboard details
        """
        return self._get(f"/shared-dashboards/{shared_dashboard_id}")
    
    @track_api_call
    def share_dashboard(
        self,
        dashboard_id: int,
        recipient_id: str,
        is_accepted: bool = False,
    ) -> Dict[str, Any]:
        """
        Share a dashboard with another user.
        
        Rate limit: 60/minute
        
        Args:
            dashboard_id (int): Dashboard ID
            recipient_id (str): Recipient user ID
            is_accepted (bool): Whether the recipient has accepted
            
        Returns:
            dict: Shared dashboard details
        """
        body = {
            "dashboard_id": dashboard_id,
            "recipient_id": recipient_id,
            "is_accepted": is_accepted,
        }
        
        return self._post("/shared-dashboards", json=body)
    
    @track_api_call
    def update_shared_dashboard(self, shared_id: int, is_accepted: bool) -> Dict[str, Any]:
        """
        Accept a shared dashboard.
        
        Rate limit: 60/minute
        
        Args:
            shared_id (int): Shared dashboard ID
            is_accepted (bool): Accept the shared dashboard
            
        Returns:
            dict: Updated shared dashboard
        """
        body = {
            "is_accepted": is_accepted,
        }
        
        return self._patch(f"/shared-dashboards/{shared_id}", json=body)
    
    @track_api_call
    def delete_shared_dashboard(self, shared_dashboard_id: int) -> None:
        """
        Delete a shared dashboard.
        
        Rate limit: 60/minute
        
        Args:
            shared_dashboard_id (int): Shared dashboard ID
            
        Returns:
            None
        """
        return self._delete(f"/shared-dashboards/{shared_dashboard_id}")
    
    @track_api_call
    def get_users_for_sharing(
        self,
        search: str = "",
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Get users that the user can share dashboards to.
        
        Rate limit: 20/minute
        
        Args:
            search (str): Search string
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of shareable users
        """
        params = {
            "search": search,
            "cursor": cursor,
        }
        
        if limit:
            params["limit"] = limit
        
        return self._get_paginated("/shared-dashboards/users", params=params, limit=limit)
