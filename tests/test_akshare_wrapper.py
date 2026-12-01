"""
Unit tests for AKShare wrapper
"""

import pytest
from tradelab.data.sources.akshare import AKShareWrapper, Config, ValidationError
from tradelab.data.sources.akshare.utils import (
    validate_date, validate_stock_code, validate_symbol,
    convert_date_format
)


class TestConfig:
    """Test Config class"""
    
    def test_config_defaults(self):
        """Test default config values"""
        config = Config()
        assert config.REQUEST_TIMEOUT == 30
        assert config.MAX_RETRIES == 3
    
    def test_config_as_dict(self):
        """Test config to dict conversion"""
        config = Config()
        config_dict = config.as_dict()
        assert isinstance(config_dict, dict)
        assert 'REQUEST_TIMEOUT' in config_dict
    
    def test_get_default_end_date(self):
        """Test default end date generation"""
        end_date = Config.get_default_end_date()
        assert len(end_date) == 8  # YYYYMMDD format
    
    def test_get_start_date_from_days_ago(self):
        """Test start date from days ago"""
        start_date = Config.get_start_date_from_days_ago(30)
        assert len(start_date) == 8  # YYYYMMDD format


class TestUtils:
    """Test utility functions"""
    
    def test_validate_date_valid(self):
        """Test valid date validation"""
        assert validate_date("20240101") is True
        assert validate_date("20231231") is True
    
    def test_validate_date_invalid(self):
        """Test invalid date validation"""
        assert validate_date("20241301") is False  # Invalid month
        assert validate_date("abc") is False
        assert validate_date("") is False
    
    def test_validate_stock_code_valid(self):
        """Test valid stock code validation"""
        assert validate_stock_code("000001") is True  # Ping An
        assert validate_stock_code("600000") is True  # Shanghai
    
    def test_validate_stock_code_invalid(self):
        """Test invalid stock code validation"""
        assert validate_stock_code("12345") is False  # Wrong length
        assert validate_stock_code("abc123") is False
    
    def test_validate_symbol_valid(self):
        """Test valid futures symbol validation"""
        assert validate_symbol("RB1901") is True
        assert validate_symbol("IF2312") is True
        assert validate_symbol("rb1901") is True  # Case insensitive
    
    def test_validate_symbol_invalid(self):
        """Test invalid futures symbol validation"""
        assert validate_symbol("123") is False
        assert validate_symbol("") is False
    
    def test_convert_date_format(self):
        """Test date format conversion"""
        result = convert_date_format("20240115", "%Y%m%d", "%Y-%m-%d")
        assert result == "2024-01-15"
    
    def test_convert_date_format_invalid(self):
        """Test invalid date format conversion"""
        with pytest.raises(ValueError):
            convert_date_format("invalid", "%Y%m%d", "%Y-%m-%d")


class TestAKShareWrapper:
    """Test AKShareWrapper class"""
    
    def test_wrapper_initialization(self):
        """Test wrapper initialization"""
        wrapper = AKShareWrapper()
        assert wrapper.config is not None
        assert wrapper.logger is not None
    
    def test_wrapper_with_custom_config(self):
        """Test wrapper with custom config"""
        config = Config()
        config.REQUEST_TIMEOUT = 60
        wrapper = AKShareWrapper(config=config)
        assert wrapper.config.REQUEST_TIMEOUT == 60
    
    def test_get_available_functions(self):
        """Test getting available functions"""
        wrapper = AKShareWrapper()
        functions = wrapper.get_available_functions()
        assert isinstance(functions, list)
        assert 'get_stock_daily' in functions
        assert len(functions) > 0
    
    def test_wrapper_repr(self):
        """Test wrapper string representation"""
        wrapper = AKShareWrapper()
        repr_str = repr(wrapper)
        assert "AKShareWrapper" in repr_str
    
    def test_validation_errors(self):
        """Test validation error handling"""
        wrapper = AKShareWrapper()
        
        # Invalid stock code
        with pytest.raises(ValidationError):
            wrapper.get_stock_daily("invalid")
        
        # Invalid symbol
        with pytest.raises(ValidationError):
            wrapper.get_futures_daily("123")


class TestSmokeFunctions:
    """Smoke tests for main functions"""
    
    @pytest.mark.skip(reason="Requires network access and akshare library")
    def test_smoke_get_stock_name_code_map(self):
        """Smoke test for get_stock_name_code_map"""
        wrapper = AKShareWrapper()
        df = wrapper.get_stock_name_code_map()
        assert df is not None
        assert not df.empty
    
    @pytest.mark.skip(reason="Requires network access and akshare library")
    def test_smoke_search_stock_by_name(self):
        """Smoke test for search_stock_by_name"""
        wrapper = AKShareWrapper()
        df = wrapper.search_stock_by_name("平安")
        assert df is not None
        assert len(df) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
