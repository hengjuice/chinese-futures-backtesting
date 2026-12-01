"""
Decorators for API call tracking and logging.
"""

import sys
import time
from functools import wraps
from typing import Any, Callable

from loguru import logger


def track_api_call(func: Callable) -> Callable:
    """
    Decorator to track API calls with timing, response metadata, and error logging.
    
    Logs:
    - Function/endpoint name
    - HTTP method (GET, POST, etc.)
    - Elapsed time in seconds
    - Response data type (dict, list, str, etc.)
    - Response dimensions:
      - For lists: count of items
      - For dicts: count of keys
      - Approximate memory size in bytes
    - Exceptions: status code, error message, response data
    """
    
    @wraps(func)
    def wrapper(*args, **kwargs) -> Any:
        func_name = func.__name__
        start_time = time.time()
        
        try:
            result = func(*args, **kwargs)
            elapsed_time = time.time() - start_time
            
            # Calculate response dimensions and type
            response_type = type(result).__name__
            dimensions = {}
            
            if isinstance(result, list):
                dimensions['count'] = len(result)
            elif isinstance(result, dict):
                dimensions['keys'] = len(result)
            
            # Estimate memory size
            try:
                memory_bytes = sys.getsizeof(result)
                dimensions['memory_bytes'] = memory_bytes
            except Exception:
                dimensions['memory_bytes'] = None
            
            logger.bind(
                endpoint=func_name,
                elapsed_time_sec=round(elapsed_time, 3),
                response_type=response_type,
                dimensions=dimensions
            ).info(f"API call successful | {func_name}")
            
            return result
            
        except Exception as e:
            elapsed_time = time.time() - start_time
            error_type = type(e).__name__
            
            # Extract status code and response data if available
            status_code = getattr(e, 'status_code', None)
            response_data = getattr(e, 'response_data', None)
            
            logger.bind(
                endpoint=func_name,
                elapsed_time_sec=round(elapsed_time, 3),
                error_type=error_type,
                status_code=status_code,
                error_message=str(e),
                response_data=response_data
            ).error(f"API call failed | {func_name}")
            
            raise
    
    return wrapper
