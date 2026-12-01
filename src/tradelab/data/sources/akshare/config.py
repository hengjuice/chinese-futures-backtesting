"""
Configuration settings for AKShare wrapper
"""

from typing import Optional, Dict, Any
from datetime import datetime, timedelta


class Config:
    """Configuration class for AKShare wrapper"""
    
    # Timeout settings
    REQUEST_TIMEOUT: int = 30
    
    # Retry settings
    MAX_RETRIES: int = 3
    RETRY_DELAY: int = 1  # seconds
    
    # Date settings
    DEFAULT_START_DATE: str = "20200101"
    DEFAULT_END_DATE: Optional[str] = None
    
    # Data cache settings
    ENABLE_CACHE: bool = True
    CACHE_EXPIRY: int = 3600  # seconds
    
    # Logging settings
    LOG_LEVEL: str = "INFO"
    LOG_TO_FILE: bool = False
    LOG_FILE: str = "akshare_wrapper.log"
    
    @classmethod
    def get_default_end_date(cls) -> str:
        """Get default end date as today in YYYYMMDD format"""
        return datetime.now().strftime("%Y%m%d")
    
    @classmethod
    def get_start_date_from_days_ago(cls, days: int) -> str:
        """Get start date from N days ago in YYYYMMDD format"""
        start_date = datetime.now() - timedelta(days=days)
        return start_date.strftime("%Y%m%d")
    
    @classmethod
    def as_dict(cls) -> Dict[str, Any]:
        """Convert config to dictionary"""
        return {
            "REQUEST_TIMEOUT": cls.REQUEST_TIMEOUT,
            "MAX_RETRIES": cls.MAX_RETRIES,
            "RETRY_DELAY": cls.RETRY_DELAY,
            "DEFAULT_START_DATE": cls.DEFAULT_START_DATE,
            "DEFAULT_END_DATE": cls.DEFAULT_END_DATE or cls.get_default_end_date(),
            "ENABLE_CACHE": cls.ENABLE_CACHE,
            "CACHE_EXPIRY": cls.CACHE_EXPIRY,
            "LOG_LEVEL": cls.LOG_LEVEL,
        }
