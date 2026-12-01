"""
Custom exceptions for AKShare wrapper
"""


class AKShareWrapperError(Exception):
    """Base exception for AKShare wrapper"""
    pass


class DataFetchError(AKShareWrapperError):
    """Exception raised when data fetching fails"""
    pass


class ValidationError(AKShareWrapperError):
    """Exception raised when parameter validation fails"""
    pass
