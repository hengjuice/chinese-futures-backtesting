# AKShare Wrapper

A user-friendly Python wrapper around the [AKShare](https://akshare.akfamily.xyz/index.html) financial data library.

## Features

- **Stock Data**: Get daily, real-time, and historical stock data for A-shares
- **Futures Data**: Access futures quotes and historical data from multiple exchanges
- **Index Data**: Retrieve data for major Chinese indices
- **Macro Data**: Economic indicators like GDP, CPI, PMI, etc.
- **Fund Data**: Public fund information and real-time quotes
- **Bond Data**: Shanghai-Shenzhen bond market data
- **Error Handling**: Custom exceptions and robust error management
- **Retry Logic**: Automatic retry with exponential backoff
- **Logging**: Built-in logging for debugging and monitoring
- **Configuration**: Easy customization via Config class

## Installation

1. Install dependencies:
```bash
pip install akshare pandas loguru
```

2. Import and use:

```python
from tradelab.data.sources.akshare import AKShareWrapper

wrapper = AKShareWrapper()
df = wrapper.get_stock_daily("000001")  # Ping An Bank
```

## Quick Examples

### Get Stock Daily Data

```python
from tradelab.data.sources.akshare import AKShareWrapper

wrapper = AKShareWrapper()

# Get daily data for a stock
df = wrapper.get_stock_daily("000001", start_date="20240101", end_date="20240131")
print(df)
```

### Search Stocks by Name
```python
# Search for stocks containing "平安" in the name
df = wrapper.search_stock_by_name("平安")
```

### Get Real-time Futures Data
```python
df = wrapper.get_futures_realtime()
```

### Get Index Data
```python
# Shanghai Composite Index (000001)
df = wrapper.get_index_daily("000001", start_date="20240101", end_date="20240131")
```

### Get Macro-Economic Data
```python
gdp_df = wrapper.get_macro_china_gdp()
cpi_df = wrapper.get_macro_china_cpi()
pmi_df = wrapper.get_macro_china_pmi()
```

### Get Fund Data
```python
fund_df = wrapper.get_fund_daily()
```

## Configuration

Customize behavior using the `Config` class:

```python
from tradelab.data.sources.akshare import AKShareWrapper, Config

config = Config()
config.REQUEST_TIMEOUT = 60
config.MAX_RETRIES = 5
config.ENABLE_CACHE = True

wrapper = AKShareWrapper(config=config)
```

### Available Config Options

- `REQUEST_TIMEOUT`: HTTP request timeout in seconds (default: 30)
- `MAX_RETRIES`: Maximum retry attempts (default: 3)
- `RETRY_DELAY`: Initial retry delay in seconds (default: 1)
- `DEFAULT_START_DATE`: Default start date for historical data (default: 20200101)
- `ENABLE_CACHE`: Enable result caching (default: True)
- `CACHE_EXPIRY`: Cache expiration time in seconds (default: 3600)
- `LOG_LEVEL`: Logging level (default: INFO)

## API Reference

### Stock Methods

- `get_stock_daily(symbol, start_date, end_date)` - Get daily stock data
- `get_stock_real_time(symbol)` - Get real-time stock data
- `get_stock_name_code_map()` - Get stock code and name mapping
- `search_stock_by_name(name)` - Search stocks by name

### Futures Methods

- `get_futures_daily(symbol, start_date, end_date)` - Get daily futures data
- `get_futures_realtime()` - Get real-time futures quotes
- `get_futures_minute(symbol, period="1")` - Get intraday minute bars (period: '1', '5', '15', '30', '60') from Sina

### Index Methods

- `get_index_daily(symbol, start_date, end_date)` - Get daily index data

### Macro Methods

- `get_macro_china_gdp()` - China GDP data
- `get_macro_china_cpi()` - China CPI data
- `get_macro_china_pmi()` - China PMI data

### Fund Methods

- `get_fund_info()` - Fund basic information
- `get_fund_daily()` - Real-time fund quotes

### Bond Methods

- `get_bond_zh_hs(start_date, end_date)` - Shanghai-Shenzhen bond data

### Utility Methods

- `retry_fetch(func, *args, **kwargs)` - Retry a fetch operation
- `get_available_functions()` - List all available methods

## Error Handling

The wrapper provides custom exceptions for better error handling:

```python
from tradelab.data.sources.akshare import AKShareWrapper, DataFetchError, ValidationError

wrapper = AKShareWrapper()

try:
    df = wrapper.get_stock_daily("invalid_code")
except ValidationError as e:
    print(f"Validation error: {e}")
except DataFetchError as e:
    print(f"Data fetch error: {e}")
```

## Logging

Enable logging to monitor operations:

```python
from loguru import logger

# The wrapper uses loguru for logging
# Configure as needed in your application
logger.enable("akshare_wrapper")
```

## Usage Examples

See [examples.py](examples.py) for more comprehensive examples.

## Stock Code Reference

- Ping An Bank: 000001
- Shanghai Stock Exchange: 600000+
- Shenzhen Stock Exchange: 000000-003999
- Beijing Stock Exchange: 830000-889999

## Common Futures Symbols

- RB: Rebar (螺纹钢)
- IF: CSI 300 Index (沪深300)
- IC: CSI 500 Index (中证500)
- I: Iron Ore (铁矿石)
- A: Soybean (豆油)
- C: Corn (玉米)

## Index Codes

- 000001: Shanghai Composite Index
- 399001: Shenzhen Component Index
- 000300: CSI 300 Index
- 000905: CSI 500 Index
- 000852: CSI 1000 Index

## Notes

- All dates should be in YYYYMMDD format
- Use retry_fetch for reliability when dealing with unstable connections
- AKShare has rate limiting, consider adding delays between requests
- See [AKShare documentation](https://akshare.akfamily.xyz/) for more data sources

## License

This wrapper is provided as-is for educational and research purposes.

## Contributing

Feel free to extend the wrapper with additional methods as needed. Follow the existing patterns for consistency.
