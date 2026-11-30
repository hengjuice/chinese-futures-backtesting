"""
Configuration settings for Bloomberg BLPAPI wrapper
"""

from typing import Dict, Any


class Config:
    """Configuration class for BlapiWrapper"""

    # Bloomberg session host/port. 127.0.0.1:8194 is the Desktop API default
    # (requires a running Bloomberg Terminal + bbcomm). For B-Pipe / Server API,
    # change HOST/PORT and pass authentication via SessionOptions.
    HOST: str = "127.0.0.1"
    PORT: int = 8194

    # Service endpoints
    REFDATA_SERVICE: str = "//blp/refdata"
    MKTDATA_SERVICE: str = "//blp/mktdata"

    # Event loop timeout (ms) for nextEvent() polls
    EVENT_TIMEOUT_MS: int = 5000

    # Maximum total wait for a single request (ms) before giving up
    REQUEST_TIMEOUT_MS: int = 60000

    # Retry settings
    MAX_RETRIES: int = 3
    RETRY_DELAY: int = 1  # seconds

    # Logging
    LOG_LEVEL: str = "INFO"

    @classmethod
    def as_dict(cls) -> Dict[str, Any]:
        """Convert config to dictionary"""
        return {
            "HOST": cls.HOST,
            "PORT": cls.PORT,
            "REFDATA_SERVICE": cls.REFDATA_SERVICE,
            "MKTDATA_SERVICE": cls.MKTDATA_SERVICE,
            "EVENT_TIMEOUT_MS": cls.EVENT_TIMEOUT_MS,
            "REQUEST_TIMEOUT_MS": cls.REQUEST_TIMEOUT_MS,
            "MAX_RETRIES": cls.MAX_RETRIES,
            "RETRY_DELAY": cls.RETRY_DELAY,
            "LOG_LEVEL": cls.LOG_LEVEL,
        }
