"""
Utility functions for AKShare wrapper
"""

import re
from datetime import datetime
from typing import Optional, List, Dict, Any
import pandas as pd
from loguru import logger


def validate_date(date_str: str, format: str = "%Y%m%d") -> bool:
    """
    Validate date string format
    
    Args:
        date_str: Date string to validate
        format: Expected date format (default: YYYYMMDD)
    
    Returns:
        True if valid, False otherwise
    """
    try:
        datetime.strptime(date_str, format)
        return True
    except (ValueError, TypeError):
        return False


def validate_stock_code(code: str) -> bool:
    """
    Validate stock code format (e.g., 000001, 600000)
    
    Args:
        code: Stock code to validate
    
    Returns:
        True if valid, False otherwise
    """
    # Chinese A stock code format: 6 digits starting with 0, 1, 3, 6, 9
    pattern = r"^[0-3,6,9]\d{5}$"
    return bool(re.match(pattern, code.strip()))


def validate_symbol(symbol: str) -> bool:
    """
    Validate futures/option symbol format
    
    Args:
        symbol: Symbol to validate
    
    Returns:
        True if valid, False otherwise
    """
    # Futures symbol format: letters + numbers (e.g., RB1901, IF2312)
    pattern = r"^[A-Z]+\d+$"
    return bool(re.match(pattern, symbol.strip().upper()))


def convert_date_format(date_str: str, from_format: str = "%Y%m%d", 
                       to_format: str = "%Y-%m-%d") -> str:
    """
    Convert date string from one format to another
    
    Args:
        date_str: Date string to convert
        from_format: Source format
        to_format: Target format
    
    Returns:
        Converted date string
    """
    try:
        date_obj = datetime.strptime(date_str, from_format)
        return date_obj.strftime(to_format)
    except (ValueError, TypeError) as e:
        logger.error(f"Date conversion error: {e}")
        raise ValueError(f"Cannot convert date {date_str} from {from_format} to {to_format}")


def sanitize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean and standardize DataFrame from AKShare
    
    Args:
        df: DataFrame to sanitize
    
    Returns:
        Cleaned DataFrame
    """
    if df is None or df.empty:
        logger.warning("Empty DataFrame received")
        return df
    
    # Remove rows with all NaN values
    df = df.dropna(how='all')
    
    # Strip whitespace from string columns
    string_columns = df.select_dtypes(include=['object']).columns
    for col in string_columns:
        df[col] = df[col].apply(lambda x: x.strip() if isinstance(x, str) else x)
    
    # Reset index
    df = df.reset_index(drop=True)
    
    return df


def format_dataframe_display(df: pd.DataFrame, max_rows: int = 10) -> str:
    """
    Format DataFrame for nice display in console
    
    Args:
        df: DataFrame to format
        max_rows: Maximum rows to display
    
    Returns:
        Formatted string representation
    """
    if df is None or df.empty:
        return "No data available"
    
    with pd.option_context('display.max_rows', max_rows, 
                          'display.max_columns', None,
                          'display.width', None):
        return df.to_string()


def merge_dataframes(dfs: List[pd.DataFrame], on: Optional[str] = None,
                    how: str = 'outer') -> pd.DataFrame:
    """
    Merge multiple DataFrames
    
    Args:
        dfs: List of DataFrames to merge
        on: Column name to merge on
        how: Type of merge ('outer', 'inner', 'left', 'right')
    
    Returns:
        Merged DataFrame
    """
    if not dfs:
        return pd.DataFrame()
    
    if len(dfs) == 1:
        return dfs[0]
    
    result = dfs[0]
    for df in dfs[1:]:
        if on:
            result = pd.merge(result, df, on=on, how=how)
        else:
            result = pd.concat([result, df], axis=0, ignore_index=True)
    
    return result


def get_logger(name: str = "akshare_wrapper"):
    """
    Get configured logger instance
    
    Args:
        name: Logger name
    
    Returns:
        Logger instance
    """
    return logger.bind(name=name)
