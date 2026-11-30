"""
Products API endpoints.
"""

from typing import Any, Dict, List, Optional

from loguru import logger

from .base import BaseFluxClient
from .decorators import track_api_call


class ProductsMixin:
    """Mixin for Products API endpoints."""
    
    @track_api_call
    def get_products(
        self,
        product_type: Optional[str] = None,
        product_group: Optional[str] = None,
        calendar_type: Optional[str] = None,
        tenor_frequency: Optional[str] = None,
        pricing_type: Optional[str] = None,
        search: str = "",
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Retrieve a list of products with various filtering options.
        
        Rate limit: 20/minute
        
        Args:
            product_type (str, optional): Filter by product type
            product_group (str, optional): Filter by product group
            calendar_type (str, optional): Filter by calendar type
            tenor_frequency (str, optional): Filter by tenor frequency
            pricing_type (str, optional): Filter by pricing type
            search (str): Search string
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of products
        """
        params = {}
        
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
        if search:
            params["search"] = search
        if limit:
            params["limit"] = limit
        if cursor:
            params["cursor"] = cursor
        
        return self._get_paginated("/products", params=params, limit=limit)
    
    @track_api_call
    def get_product(self, product_id_or_symbol: str) -> Dict[str, Any]:
        """
        Fetch a product by product ID or symbol.
        
        Rate limit: 60/minute
        
        Args:
            product_id_or_symbol (str): Product ID or symbol
            
        Returns:
            dict: Product details
        """
        return self._get(f"/products/{product_id_or_symbol}")
    
    @track_api_call
    def get_related_products(self, product_id_or_symbol: str) -> List[Dict[str, Any]]:
        """
        Find all closely related products to a given product.
        
        Rate limit: 60/minute
        
        Args:
            product_id_or_symbol (str): Product ID or symbol
            
        Returns:
            list: List of related products
        """
        return self._get(f"/products/{product_id_or_symbol}/related")
    
    @track_api_call
    def get_contracts(
        self,
        product_type: Optional[str] = None,
        product_group: Optional[str] = None,
        product_symbol: str = "",
        expired: bool = False,
        disabled: bool = False,
        pricing_type: Optional[str] = None,
        frequency: Optional[str] = None,
        tradable: Optional[bool] = None,
        search: str = "",
        limit: Optional[int] = None,
        cursor: str = "",
    ) -> List[Dict[str, Any]]:
        """
        Fetch a list of contracts based on various filters.
        
        Rate limit: 20/minute
        
        Args:
            product_type (str, optional): Filter by product type
            product_group (str, optional): Filter by product group
            product_symbol (str): Filter by product symbol
            expired (bool): Include expired contracts
            disabled (bool): Include disabled contracts
            pricing_type (str, optional): Filter by pricing type
            frequency (str, optional): Filter by frequency
            tradable (bool, optional): Filter by tradable status
            search (str): Search string
            limit (int, optional): Limit the number of results
            cursor (str): Cursor for pagination
            
        Returns:
            list: List of contracts
        """
        params = {
            "product_symbol": product_symbol,
            "expired": expired,
            "disabled": disabled,
            "search": search,
            "cursor": cursor,
        }
        
        if product_type:
            params["product_type"] = product_type
        if product_group:
            params["product_group"] = product_group
        if pricing_type:
            params["pricing_type"] = pricing_type
        if frequency:
            params["frequency"] = frequency
        if tradable is not None:
            params["tradable"] = tradable
        if limit:
            params["limit"] = limit
        
        return self._get("/contracts", params=params)
    
    @track_api_call
    def get_contract(self, contract_symbol: str) -> Dict[str, Any]:
        """
        Fetch an existing contract by contract symbol.
        
        Rate limit: 60/minute
        
        Args:
            contract_symbol (str): Contract symbol
            
        Returns:
            dict: Contract details
        """
        return self._get(f"/contracts/{contract_symbol}")
    
    @track_api_call
    def get_tenors(
        self,
        frequency: Optional[str] = None,
        start: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Fetch the product tenors.
        
        Rate limit: 20/minute
        
        Args:
            frequency (str, optional): Filter by frequency
            start (str, optional): Start date (YYYY-MM-DD)
            
        Returns:
            list: List of tenors
        """
        params = {}
        
        if frequency:
            params["frequency"] = frequency
        if start:
            params["start"] = start
        
        return self._get("/tenors", params=params)
"""
Products and Contracts API endpoints
"""

from typing import Optional, Dict, Any, List
from loguru import logger
from .base import BaseFluxClient


class ProductsAPI(BaseFluxClient):
    """Products and contracts endpoints"""
    
    def get_products(self, search: str = "", product_type: Optional[str] = None,
                    product_group: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get list of products with filtering options.
        Rate limit: 20/minute
        
        Args:
            search: Search string
            product_type: Filter by product type
            product_group: Filter by product group
            limit: Limit results per page
        
        Returns:
            List of product objects
        """
        logger.info("get_products from ProductsAPI")
        params = {"limit": limit}
        if search:
            params["search"] = search
        if product_type:
            params["ProductType"] = product_type
        if product_group:
            params["ProductGroup"] = product_group
        
        return self._get_paginated("products", params)
    
    def get_product(self, product_id_or_symbol: str) -> Dict[str, Any]:
        """
        Get a single product by ID or symbol.
        Rate limit: 60/minute
        
        Args:
            product_id_or_symbol: Product ID or symbol
        
        Returns:
            Product object
        """
        return self._request("GET", f"products/{product_id_or_symbol}")
    
    def get_related_products(self, product_id_or_symbol: str) -> List[Dict[str, Any]]:
        """
        Find all closely related products to a given product.
        Rate limit: 60/minute
        
        Args:
            product_id_or_symbol: Product ID or symbol
        
        Returns:
            List of related product objects
        """
        return self._request("GET", f"products/{product_id_or_symbol}/related")
    
    def get_contracts(self, product_symbol: str = "", expired: bool = False,
                     disabled: bool = False, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get list of contracts with filtering options.
        Rate limit: 20/minute
        
        Args:
            product_symbol: Filter by product symbol
            expired: Include expired contracts
            disabled: Include disabled contracts
            limit: Limit results per page
        
        Returns:
            List of contract objects
        """
        params = {"limit": limit}
        if product_symbol:
            params["product_symbol"] = product_symbol
        if expired:
            params["expired"] = expired
        if disabled:
            params["disabled"] = disabled
        return self._get_paginated("contracts", params)
    
    def get_contract(self, contract_symbol: str) -> Dict[str, Any]:
        """
        Get a single contract by symbol.
        Rate limit: 60/minute
        
        Args:
            contract_symbol: Contract symbol
        
        Returns:
            Contract object
        """
        return self._request("GET", f"contracts/{contract_symbol}")
    
    def get_tenors(self, frequency: Optional[str] = None, start: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get product tenors.
        Rate limit: 20/minute
        
        Args:
            frequency: Filter by tenor frequency
            start: Start date for tenors
        
        Returns:
            List of tenor objects
        """
        params = {}
        if frequency:
            params["frequency"] = frequency
        if start:
            params["start"] = start
        
        return self._get_paginated("tenors", params)
