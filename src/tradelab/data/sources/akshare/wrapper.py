"""
Main AKShare wrapper class providing convenient access to financial data
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
import pandas as pd
from loguru import logger
import akshare as ak
from time import sleep

from .config import Config
from .exceptions import DataFetchError, ValidationError
from .utils import (
    validate_date, validate_stock_code, validate_symbol,
    sanitize_dataframe, convert_date_format, get_logger
)


class AKShareWrapper:
    """
    Wrapper class for AKShare library
    Provides convenient methods for accessing financial data
    """
    
    def __init__(self, config: Optional[Config] = None):
        """
        Initialize AKShareWrapper
        
        Args:
            config: Configuration object (uses defaults if None)
        """
        self.config = config or Config()
        self.logger = get_logger("AKShareWrapper")
        self.logger.info("AKShareWrapper initialized")
    
    # ==================== Stock Data Methods ====================
    
    def get_stock_daily(self, symbol: str, start_date: Optional[str] = None,
                       end_date: Optional[str] = None) -> pd.DataFrame:
        """
        Get daily stock data for A-share stocks
        
        Args:
            symbol: Stock symbol (e.g., '000001' for Ping An Bank)
            start_date: Start date in YYYYMMDD format
            end_date: End date in YYYYMMDD format
        
        Returns:
            DataFrame with historical daily data
        """
        try:
            if not validate_stock_code(symbol):
                raise ValidationError(f"Invalid stock code: {symbol}")
            
            start_date = start_date or self.config.DEFAULT_START_DATE
            end_date = end_date or self.config.get_default_end_date()
            
            if not validate_date(start_date) or not validate_date(end_date):
                raise ValidationError("Invalid date format. Use YYYYMMDD")
            
            self.logger.info(f"Fetching daily data for {symbol} from {start_date} to {end_date}")
            
            df = ak.stock_zh_a_hist(symbol=symbol, start_date=start_date, end_date=end_date)
            return sanitize_dataframe(df)
        
        except ValidationError:
            raise
        except Exception as e:
            self.logger.error(f"Failed to fetch stock data: {e}")
            raise DataFetchError(f"Failed to fetch stock daily data for {symbol}: {e}")
    
    def get_stock_name_code_map(self) -> pd.DataFrame:
        """
        Get mapping of stock codes and names for all A-shares
        
        Returns:
            DataFrame with stock code and name mapping
        """
        try:
            self.logger.info("Fetching stock code and name mapping")
            df = ak.stock_info_a_code_name()
            return sanitize_dataframe(df)
        
        except Exception as e:
            self.logger.error(f"Failed to fetch stock name map: {e}")
            raise DataFetchError(f"Failed to fetch stock name map: {e}")
    
    def get_stock_real_time(self, symbol: str) -> pd.DataFrame:
        """
        Get real-time stock data using Sina source
        
        Args:
            symbol: Stock symbol or list of symbols
        
        Returns:
            DataFrame with real-time data
        """
        try:
            if not validate_stock_code(symbol):
                raise ValidationError(f"Invalid stock code: {symbol}")
            
            self.logger.info(f"Fetching real-time data for {symbol}")
            df = ak.stock_zh_a_spot()
            df = df[df['代码'] == symbol]
            return sanitize_dataframe(df)
        
        except ValidationError:
            raise
        except Exception as e:
            self.logger.error(f"Failed to fetch real-time data: {e}")
            raise DataFetchError(f"Failed to fetch real-time data for {symbol}: {e}")
    
    def search_stock_by_name(self, name: str) -> pd.DataFrame:
        """
        Search stocks by name substring
        
        Args:
            name: Stock name or partial name
        
        Returns:
            DataFrame with matching stocks
        """
        try:
            df = self.get_stock_name_code_map()
            result = df[df['名称'].str.contains(name, na=False)]
            return sanitize_dataframe(result)
        
        except Exception as e:
            self.logger.error(f"Failed to search stocks: {e}")
            raise DataFetchError(f"Failed to search stocks by name '{name}': {e}")
    
    # ==================== Futures Data Methods ====================
    
    def get_futures_daily(self, symbol: str, start_date: Optional[str] = None,
                         end_date: Optional[str] = None) -> pd.DataFrame:
        """
        Get daily futures data
        
        Args:
            symbol: Futures symbol (e.g., 'RB0000' for main contract)
            start_date: Start date in YYYYMMDD format
            end_date: End date in YYYYMMDD format
        
        Returns:
            DataFrame with historical daily data
        """
        try:
            if not validate_symbol(symbol):
                raise ValidationError(f"Invalid futures symbol: {symbol}")
            
            start_date = start_date or self.config.DEFAULT_START_DATE
            end_date = end_date or self.config.get_default_end_date()
            
            self.logger.info(f"Fetching futures daily data for {symbol}")
            
            # Try using futures data from East Money
            df = ak.futures_hist_em(symbol=symbol, start_date=start_date, end_date=end_date)
            return sanitize_dataframe(df)
        
        except ValidationError:
            raise
        except Exception as e:
            self.logger.error(f"Failed to fetch futures data: {e}")
            raise DataFetchError(f"Failed to fetch futures data for {symbol}: {e}")
    
    def get_futures_realtime(self) -> pd.DataFrame:
        """
        Get real-time futures data

        Returns:
            DataFrame with real-time futures quotes
        """
        try:
            self.logger.info("Fetching real-time futures data")
            df = ak.futures_zh_realtime()
            return sanitize_dataframe(df)

        except Exception as e:
            self.logger.error(f"Failed to fetch real-time futures data: {e}")
            raise DataFetchError(f"Failed to fetch real-time futures data: {e}")

    def get_futures_minute(self, symbol: str, period: str = "1") -> pd.DataFrame:
        """
        Get intraday minute-level data for Chinese futures from Sina

        Args:
            symbol: Futures contract symbol (e.g., 'RB2410', 'IF2406').
                Use a specific contract code, not a continuous main code.
            period: Bar period in minutes. One of '1', '5', '15', '30', '60'.

        Returns:
            DataFrame with minute-level OHLCV bars
        """
        valid_periods = {"1", "5", "15", "30", "60"}
        try:
            if not validate_symbol(symbol):
                raise ValidationError(f"Invalid futures symbol: {symbol}")
            if str(period) not in valid_periods:
                raise ValidationError(
                    f"Invalid period '{period}'. Must be one of {sorted(valid_periods)}"
                )

            self.logger.info(f"Fetching {period}-min futures bars for {symbol}")
            df = ak.futures_zh_minute_sina(symbol=symbol, period=str(period))
            return sanitize_dataframe(df)

        except ValidationError:
            raise
        except Exception as e:
            self.logger.error(f"Failed to fetch futures minute data: {e}")
            raise DataFetchError(
                f"Failed to fetch {period}-min futures data for {symbol}: {e}"
            )

    # ==================== Index Data Methods ====================
    
    def get_index_daily(self, symbol: str, start_date: Optional[str] = None,
                       end_date: Optional[str] = None) -> pd.DataFrame:
        """
        Get daily index data
        
        Args:
            symbol: Index symbol (e.g., '000001' for Shanghai Composite)
            start_date: Start date in YYYYMMDD format
            end_date: End date in YYYYMMDD format
        
        Returns:
            DataFrame with historical daily data
        """
        try:
            start_date = start_date or self.config.DEFAULT_START_DATE
            end_date = end_date or self.config.get_default_end_date()
            
            self.logger.info(f"Fetching index daily data for {symbol}")
            
            df = ak.stock_zh_index_daily(symbol=symbol, start_date=start_date, end_date=end_date)
            return sanitize_dataframe(df)
        
        except Exception as e:
            self.logger.error(f"Failed to fetch index data: {e}")
            raise DataFetchError(f"Failed to fetch index daily data for {symbol}: {e}")
    
    # ==================== Macro Data Methods ====================
    
    def get_macro_china_gdp(self) -> pd.DataFrame:
        """
        Get China GDP data from Jin Shi
        
        Returns:
            DataFrame with GDP data
        """
        try:
            self.logger.info("Fetching China GDP data")
            df = ak.macro_china_gdp()
            return sanitize_dataframe(df)
        
        except Exception as e:
            self.logger.error(f"Failed to fetch macro data: {e}")
            raise DataFetchError(f"Failed to fetch China GDP data: {e}")
    
    def get_macro_china_cpi(self) -> pd.DataFrame:
        """
        Get China CPI data
        
        Returns:
            DataFrame with CPI data
        """
        try:
            self.logger.info("Fetching China CPI data")
            df = ak.macro_china_cpi()
            return sanitize_dataframe(df)
        
        except Exception as e:
            self.logger.error(f"Failed to fetch CPI data: {e}")
            raise DataFetchError(f"Failed to fetch China CPI data: {e}")
    
    def get_macro_china_pmi(self) -> pd.DataFrame:
        """
        Get China PMI data
        
        Returns:
            DataFrame with PMI data
        """
        try:
            self.logger.info("Fetching China PMI data")
            df = ak.macro_china_pmi_yearly()
            return sanitize_dataframe(df)
        
        except Exception as e:
            self.logger.error(f"Failed to fetch PMI data: {e}")
            raise DataFetchError(f"Failed to fetch China PMI data: {e}")
    
    # ==================== Fund Data Methods ====================
    
    def get_fund_info(self) -> pd.DataFrame:
        """
        Get basic information for all public funds
        
        Returns:
            DataFrame with fund basic information
        """
        try:
            self.logger.info("Fetching fund basic information")
            df = ak.fund_name_em()
            return sanitize_dataframe(df)
        
        except Exception as e:
            self.logger.error(f"Failed to fetch fund info: {e}")
            raise DataFetchError(f"Failed to fetch fund information: {e}")
    
    def get_fund_daily(self) -> pd.DataFrame:
        """
        Get real-time fund quotes
        
        Returns:
            DataFrame with real-time fund data
        """
        try:
            self.logger.info("Fetching real-time fund data")
            df = ak.fund_open_fund_daily_em()
            return sanitize_dataframe(df)
        
        except Exception as e:
            self.logger.error(f"Failed to fetch daily fund data: {e}")
            raise DataFetchError(f"Failed to fetch daily fund data: {e}")
    
    # ==================== Bond Data Methods ====================
    
    def get_bond_zh_hs(self, start_date: Optional[str] = None,
                       end_date: Optional[str] = None) -> pd.DataFrame:
        """
        Get Shanghai-Shenzhen bond data
        
        Args:
            start_date: Start date in YYYYMMDD format
            end_date: End date in YYYYMMDD format
        
        Returns:
            DataFrame with bond data
        """
        try:
            start_date = start_date or self.config.DEFAULT_START_DATE
            end_date = end_date or self.config.get_default_end_date()
            
            self.logger.info("Fetching bond data")
            df = ak.bond_zh_hs_daily(start_date=start_date, end_date=end_date)
            return sanitize_dataframe(df)
        
        except Exception as e:
            self.logger.error(f"Failed to fetch bond data: {e}")
            raise DataFetchError(f"Failed to fetch bond data: {e}")
    
    # ==================== Utility Methods ====================
    
    def retry_fetch(self, func, *args, max_retries: Optional[int] = None, **kwargs) -> Any:
        """
        Retry a fetch operation with exponential backoff
        
        Args:
            func: Function to call
            *args: Arguments to pass
            max_retries: Maximum number of retries (uses config if None)
            **kwargs: Keyword arguments
        
        Returns:
            Result from function
        """
        max_retries = max_retries or self.config.MAX_RETRIES
        retry_delay = self.config.RETRY_DELAY
        
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if attempt < max_retries - 1:
                    self.logger.warning(
                        f"Attempt {attempt + 1} failed: {e}. Retrying in {retry_delay}s..."
                    )
                    sleep(retry_delay)
                    retry_delay *= 2
                else:
                    raise
    
    def get_available_functions(self) -> List[str]:
        """
        Get list of available wrapper methods
        
        Returns:
            List of public method names
        """
        methods = [method for method in dir(self)
                  if not method.startswith('_') and callable(getattr(self, method))
                  and method not in ['retry_fetch', 'get_available_functions']]
        return sorted(methods)
    
    def __repr__(self) -> str:
        return f"AKShareWrapper(config={self.config.as_dict()})"
