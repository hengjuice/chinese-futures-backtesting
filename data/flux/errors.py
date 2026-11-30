"""
Custom exceptions for Flux API wrapper.
"""


class FluxAPIError(Exception):
    """Base exception for Flux API errors."""
    
    def __init__(self, message: str, status_code: int = None, response_data: dict = None):
        self.message = message
        self.status_code = status_code
        self.response_data = response_data or {}
        super().__init__(self.message)


class AuthenticationError(FluxAPIError):
    """Raised when authentication fails (401)."""
    pass


class AuthorizationError(FluxAPIError):
    """Raised when user lacks permissions (403)."""
    pass


class NotFoundError(FluxAPIError):
    """Raised when resource is not found (404)."""
    pass


class ValidationError(FluxAPIError):
    """Raised when request validation fails (422)."""
    
    def __init__(self, message: str, status_code: int = 422, response_data: dict = None):
        super().__init__(message, status_code, response_data)
        self.errors = response_data.get('errors', []) if response_data else []


class RateLimitError(FluxAPIError):
    """Raised when API rate limit is exceeded (429)."""
    
    def __init__(self, message: str, retry_after: int = None, response_data: dict = None):
        super().__init__(message, 429, response_data)
        self.retry_after = retry_after


class ServerError(FluxAPIError):
    """Raised when server returns 5xx error."""
    pass


class BadRequestError(FluxAPIError):
    """Raised when request is malformed (400)."""
    pass
