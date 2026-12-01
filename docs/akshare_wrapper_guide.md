# AKShare Wrapper - Overview

## What's Been Created

A comprehensive, production-ready wrapper around the AKShare financial data library with the following structure:

### 📁 Package Structure
```
aks/
├── __init__.py          # Package initialization and exports
├── wrapper.py           # Main AKShareWrapper class
├── config.py            # Configuration management
├── exceptions.py        # Custom exception classes
├── utils.py             # Utility functions for validation and data processing
├── examples.py          # Usage examples and patterns
├── test_wrapper.py      # Unit tests
└── README.md            # Comprehensive documentation
```

## 🎯 Key Features

### 1. **Main Wrapper Class** (`wrapper.py`)
- `AKShareWrapper`: Easy-to-use interface for accessing AKShare data
- Methods organized by data type (stocks, futures, indices, macros, funds, bonds)
- Error handling with custom exceptions
- Automatic retry with exponential backoff
- Logging support via loguru

### 2. **Data Access Methods**

#### Stock Data
- `get_stock_daily()` - Historical daily data
- `get_stock_real_time()` - Real-time quotes
- `get_stock_name_code_map()` - Stock code directory
- `search_stock_by_name()` - Name-based search

#### Futures Data
- `get_futures_daily()` - Historical futures data
- `get_futures_realtime()` - Real-time futures quotes

#### Index Data
- `get_index_daily()` - Daily index data

#### Macro Data
- `get_macro_china_gdp()` - GDP statistics
- `get_macro_china_cpi()` - CPI data
- `get_macro_china_pmi()` - PMI indicators

#### Fund Data
- `get_fund_info()` - Fund directory
- `get_fund_daily()` - Real-time fund quotes

#### Bond Data
- `get_bond_zh_hs()` - Shanghai-Shenzhen bonds

### 3. **Configuration System** (`config.py`)
- Customizable timeouts, retries, dates, caching
- Helper methods for date handling
- Easy conversion to dictionary format

### 4. **Utilities** (`utils.py`)
- Date validation and conversion
- Stock code validation
- Futures symbol validation
- DataFrame cleaning and formatting
- Logging helpers
- DataFrame merging utilities

### 5. **Exception Handling** (`exceptions.py`)
- `AKShareWrapperError` - Base exception
- `DataFetchError` - Data retrieval failures
- `ValidationError` - Parameter validation failures

### 6. **Testing** (`test_wrapper.py`)
- Unit tests for configuration
- Validation function tests
- Wrapper initialization tests
- Error handling tests
- Smoke tests (requiring network)

### 7. **Documentation**
- Comprehensive README with examples
- Usage patterns and quick start
- API reference
- Stock codes and futures symbols reference
- Configuration guide

## 🚀 Quick Usage

```python
from tradelab.data.sources.akshare import AKShareWrapper

# Initialize wrapper
wrapper = AKShareWrapper()

# Get stock data
df = wrapper.get_stock_daily("000001", start_date="20240101", end_date="20240131")

# Search stocks
df = wrapper.search_stock_by_name("平安")

# Get real-time futures
df = wrapper.get_futures_realtime()

# Get macro data
gdp_df = wrapper.get_macro_china_gdp()

# List available methods
methods = wrapper.get_available_functions()
```

## 📋 Installation Requirements

```bash
pip install akshare pandas loguru
```

## 🔧 Configuration Example

```python
from tradelab.data.sources.akshare import AKShareWrapper, Config

config = Config()
config.REQUEST_TIMEOUT = 60
config.MAX_RETRIES = 5
config.ENABLE_CACHE = True

wrapper = AKShareWrapper(config=config)
```

## 🛡️ Error Handling

```python
from tradelab.data.sources.akshare import AKShareWrapper, DataFetchError, ValidationError

wrapper = AKShareWrapper()

try:
    df = wrapper.get_stock_daily("000001")
except ValidationError as e:
    print(f"Validation error: {e}")
except DataFetchError as e:
    print(f"Data fetch error: {e}")
```

## 📚 Data Categories Supported

- **Stocks**: A-shares, Hong Kong stocks, US stocks
- **Futures**: All major Chinese exchanges (CFFEX, SHFE, DCE, CZCE, GFEX)
- **Indices**: Shanghai, Shenzhen, CSI indices
- **Bonds**: Corporate and government bonds
- **Options**: Stock options, commodity options
- **Funds**: Public and private funds
- **Forex**: Currency pairs and exchange rates
- **Cryptos**: Cryptocurrency data
- **Macro**: Economic indicators, policy data
- **And 100+ other data categories from AKShare**

## 🔄 Extensibility

The wrapper is designed to be easily extended:

```python
class AKShareWrapper:
    # Add new method following the pattern
    def get_new_data_type(self, param1, param2):
        try:
            self.logger.info(f"Fetching new data...")
            df = ak.some_akshare_function(param1, param2)
            return sanitize_dataframe(df)
        except Exception as e:
            self.logger.error(f"Failed: {e}")
            raise DataFetchError(f"Failed to fetch: {e}")
```

## 🎓 Best Practices

1. **Always validate inputs** using provided validation functions
2. **Use the retry mechanism** for network reliability
3. **Configure appropriate timeouts** for your use case
4. **Enable caching** for frequently accessed data
5. **Check error types** for proper error handling
6. **Review the documentation** for parameter formats
7. **Use the get_available_functions()** to explore capabilities

## 📊 Integration with Existing Project

The wrapper integrates nicely with your existing `sina_scraper.py`:

```python
# In your sina_scraper.py or other modules
from tradelab.data.sources.akshare import AKShareWrapper

wrapper = AKShareWrapper()

# Use alongside existing Sina Finance scraping
sina_data = get_sina_data(...)
aks_data = wrapper.get_stock_daily("000001")

# Combine and analyze both sources
combined = merge_data(sina_data, aks_data)
```

## 🔗 References

- AKShare Documentation: https://akshare.akfamily.xyz/
- AKShare GitHub: https://github.com/akfamily/akshare
- Date Formats: YYYYMMDD (20240115 = January 15, 2024)

## ✅ Next Steps

1. Install `akshare`: `pip install akshare`
2. Run examples: `python aks/examples.py`
3. Run tests: `pytest aks/test_wrapper.py`
4. Read README.md for comprehensive guide
5. Extend wrapper with additional methods as needed
6. Integrate with your project!

---

Ready to use! The wrapper provides a clean, Pythonic interface to hundreds of financial data sources through AKShare.
