"""
Base Flux API client with HTTP methods, pagination, and error handling.
"""

import os
from io import StringIO
from typing import Any, Dict, List, Optional

import requests
from loguru import logger

from .decorators import track_api_call
from .errors import (
    AuthenticationError,
    AuthorizationError,
    BadRequestError,
    FluxAPIError,
    NotFoundError,
    RateLimitError,
    ServerError,
    ValidationError,
)


class BaseFluxClient:
    """
    Base client for Flux API with HTTP methods, pagination, and error handling.
    
    Attributes:
        api_key (str): API key for authentication
        session (requests.Session): Requests session with auth header
        BASE_URL (str): Base URL for API endpoints
    """
    
    BASE_URL = "https://api.onyxhub.co/v1"
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the Flux API client.
        
        Args:
            api_key (str, optional): API key. If not provided, loads from FLUX_API_KEY env var.
            
        Raises:
            ValueError: If API key is not provided and FLUX_API_KEY env var is not set.
        """
        self.api_key = api_key or os.getenv("FLUX_API_KEY")
        
        if not self.api_key:
            raise ValueError(
                "API key not provided. Set FLUX_API_KEY environment variable or pass api_key to constructor."
            )
        
        # Initialize session with Bearer token
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {self.api_key}",
            "User-Agent": "FluxAPIWrapper/1.0",
        })
        
        logger.info(f"Flux API client initialized | Base URL: {self.BASE_URL}")
    
    def _handle_response_error(self, response: requests.Response) -> None:
        """
        Handle HTTP response errors by raising appropriate exceptions.
        
        Args:
            response (requests.Response): Response object to check
            
        Raises:
            Appropriate FluxAPIError subclass based on status code
        """
        status_code = response.status_code
        
        try:
            response_data = response.json()
        except Exception:
            response_data = {"body": response.text}
        
        error_message = response_data.get("detail", response.text or f"HTTP {status_code}")
        
        if status_code == 400:
            raise BadRequestError(error_message, status_code, response_data)
        elif status_code == 401:
            raise AuthenticationError(
                "Unauthorized. Invalid or expired API key.",
                status_code,
                response_data
            )
        elif status_code == 403:
            raise AuthorizationError(
                "Forbidden. Your API key lacks permissions for this resource.",
                status_code,
                response_data
            )
        elif status_code == 404:
            raise NotFoundError(
                f"Resource not found: {error_message}",
                status_code,
                response_data
            )
        elif status_code == 422:
            raise ValidationError(
                f"Validation error: {error_message}",
                status_code,
                response_data
            )
        elif status_code == 429:
            retry_after = response.headers.get("Retry-After")
            retry_after_int = int(retry_after) if retry_after else None
            raise RateLimitError(
                "Rate limit exceeded. Too many requests.",
                retry_after_int,
                response_data
            )
        elif 500 <= status_code < 600:
            raise ServerError(
                f"Server error ({status_code}): {error_message}",
                status_code,
                response_data
            )
        else:
            raise FluxAPIError(
                f"HTTP {status_code}: {error_message}",
                status_code,
                response_data
            )
    
    @track_api_call
    def _get(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any] | List[Any]:
        """
        Make a GET request to the API.
        
        Args:
            endpoint (str): API endpoint (without base URL)
            params (dict, optional): Query parameters
            headers (dict, optional): Additional headers to merge with session headers
            
        Returns:
            dict | list: JSON response data
            
        Raises:
            FluxAPIError: If request fails
        """
        url = f"{self.BASE_URL}{endpoint}"
        # Merge provided headers with session headers
        request_headers = {**self.session.headers, **(headers or {})}
        
        logger.debug(f"GET {endpoint} | params: {params}")
        
        response = self.session.get(url, params=params, headers=request_headers)
        
        if not response.ok:
            self._handle_response_error(response)
        
        return response.json()
    
    @track_api_call
    def _post(
        self,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Make a POST request to the API.
        
        Args:
            endpoint (str): API endpoint
            data (dict, optional): Form data
            json (dict, optional): JSON body
            headers (dict, optional): Additional headers
            
        Returns:
            dict: JSON response data
            
        Raises:
            FluxAPIError: If request fails
        """
        url = f"{self.BASE_URL}{endpoint}"
        request_headers = {**(headers or {})}
        
        logger.debug(f"POST {endpoint} | json: {json}, data: {data}")
        
        response = self.session.post(
            url,
            data=data,
            json=json,
            headers=request_headers
        )
        
        if not response.ok:
            self._handle_response_error(response)
        
        return response.json()
    
    @track_api_call
    def _patch(
        self,
        endpoint: str,
        json: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        """
        Make a PATCH request to the API.
        
        Args:
            endpoint (str): API endpoint
            json (dict, optional): JSON body
            headers (dict, optional): Additional headers
            
        Returns:
            dict: JSON response data
            
        Raises:
            FluxAPIError: If request fails
        """
        url = f"{self.BASE_URL}{endpoint}"
        request_headers = {**(headers or {})}
        
        logger.debug(f"PATCH {endpoint} | json: {json}")
        
        response = self.session.patch(url, json=json, headers=request_headers)
        
        if not response.ok:
            self._handle_response_error(response)
        
        return response.json()
    
    @track_api_call
    def _delete(
        self,
        endpoint: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Make a DELETE request to the API.
        
        Args:
            endpoint (str): API endpoint
            headers (dict, optional): Additional headers
            
        Returns:
            dict | None: JSON response data (may be None for 204 responses)
            
        Raises:
            FluxAPIError: If request fails
        """
        url = f"{self.BASE_URL}{endpoint}"
        request_headers = {**(headers or {})}
        
        logger.debug(f"DELETE {endpoint}")
        
        response = self.session.delete(url, headers=request_headers)
        
        if not response.ok:
            self._handle_response_error(response)
        
        # 204 No Content
        if response.status_code == 204:
            return None
        
        return response.json() if response.text else None
    
    @track_api_call
    def _get_paginated(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Fetch all paginated results from an endpoint using cursor-based pagination.
        
        The API uses the x-cursor header to indicate the cursor for the next page.
        This method automatically handles pagination and returns all results.
        
        Args:
            endpoint (str): API endpoint
            params (dict, optional): Query parameters
            limit (int, optional): Limit parameter for API (items per page)
            
        Returns:
            list: All results across all pages
            
        Raises:
            FluxAPIError: If any request fails
        """
        all_results = []
        params = params or {}
        
        if limit:
            params['limit'] = limit
        
        while True:
            logger.debug(f"Fetching page | endpoint: {endpoint}, cursor: {params.get('cursor')}")
            
            # Use session.get directly to capture response headers
            url = f"{self.BASE_URL}{endpoint}"
            request_headers = {**self.session.headers}
            
            response = self.session.get(url, params=params, headers=request_headers)
            
            if not response.ok:
                self._handle_response_error(response)
            
            response_data = response.json()
            
            # Handle both list and dict responses (some endpoints return wrapped data)
            if isinstance(response_data, list):
                all_results.extend(response_data)
            elif isinstance(response_data, dict):
                # For endpoints that return data nested in an object
                all_results.append(response_data)
            
            # Check for cursor in response headers
            cursor = response.headers.get('x-cursor')
            if cursor:
                params['cursor'] = cursor
            else:
                break
        
        return all_results
    
    @track_api_call
    def _get_csv(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
    ):
        """
        Fetch data in CSV format.
        
        Sets Accept header to 'text/csv' for endpoints that support CSV streaming.
        
        Args:
            endpoint (str): API endpoint
            params (dict, optional): Query parameters
            
        Returns:
            StringIO | DataFrame: CSV data as StringIO object or pandas DataFrame
            
        Raises:
            FluxAPIError: If request fails
        """
        import pandas as pd
        
        url = f"{self.BASE_URL}{endpoint}"
        headers = {"Accept": "text/csv"}
        
        logger.debug(f"GET (CSV) {endpoint} | params: {params}")
        
        response = self.session.get(url, params=params, headers=headers)
        
        if not response.ok:
            self._handle_response_error(response)
        
        # Try to return as pandas DataFrame if pandas is available
        try:
            return pd.read_csv(StringIO(response.text))
        except Exception:
            return StringIO(response.text)
    
    def close(self) -> None:
        """Close the session."""
        self.session.close()
        logger.info("Flux API client session closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
