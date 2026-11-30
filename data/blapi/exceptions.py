"""
Custom exceptions for BLPAPI wrapper
"""


class BlapiWrapperError(Exception):
    """Base exception for BLPAPI wrapper"""
    pass


class SessionError(BlapiWrapperError):
    """Raised when session start/stop or service-open fails"""
    pass


class RequestError(BlapiWrapperError):
    """Raised when sending a request fails"""
    pass


class ResponseError(BlapiWrapperError):
    """Raised when Bloomberg returns a responseError or securityError element"""
    pass


class ValidationError(BlapiWrapperError):
    """Raised when input parameters fail validation"""
    pass
