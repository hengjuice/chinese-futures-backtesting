"""
AKShare Wrapper Package
A user-friendly wrapper around AKShare financial data library
"""

from .wrapper import AKShareWrapper
from .exceptions import AKShareWrapperError, DataFetchError, ValidationError
from .config import Config

__version__ = "0.1.0"
__all__ = [
    "AKShareWrapper",
    "AKShareWrapperError",
    "DataFetchError",
    "ValidationError",
    "Config",
]
