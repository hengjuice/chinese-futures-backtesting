"""
Quick Start Guide for AKShare Wrapper
A practical guide to get started immediately
"""

# Installation
# pip install akshare pandas loguru

# ==================== BASIC SETUP ====================

from tradelab.data.sources.akshare import AKShareWrapper, Config

# Create wrapper with default settings
wrapper = AKShareWrapper()

# Or with custom configuration
config = Config()
config.REQUEST_TIMEOUT = 60
config.MAX_RETRIES = 5
wrapper = AKShareWrapper(config=config)


# ==================== STOCK DATA ====================

# Get daily data for a stock
stock_daily = wrapper.get_stock_daily(
    symbol="000001",  # Ping An Bank
    start_date="20240101",
    end_date="20240131"
)
print("Stock Daily Data:")
print(stock_daily.head())

# Search for stocks by name
search_result = wrapper.search_stock_by_name("平安")
print("\nSearch Results:")
print(search_result[['代码', '名称']])

# Get all stock codes and names
all_stocks = wrapper.get_stock_name_code_map()
print(f"\nTotal stocks available: {len(all_stocks)}")

# Get real-time data for a single stock
real_time = wrapper.get_stock_real_time("000001")
if not real_time.empty:
    print("\nReal-time Data:")
    print(real_time.iloc[0])


# ==================== FUTURES DATA ====================

# Get real-time futures
futures_realtime = wrapper.get_futures_realtime()
print("\nTop 5 Futures (by trading volume):")
print(futures_realtime[['品种', '最新价', '涨跌幅', '成交量']].head())

# Get historical futures data
futures_daily = wrapper.get_futures_daily(
    symbol="RB0000",  # Main contract for Rebar
    start_date="20240101",
    end_date="20240131"
)
print("\nFutures Historical Data:")
print(futures_daily.head())


# ==================== INDEX DATA ====================

# Shanghai Composite Index (000001)
# Shenzhen Component (399001)
# CSI 300 (000300)
# CSI 500 (000905)

index_data = wrapper.get_index_daily(
    symbol="000001",  # Shanghai Composite
    start_date="20240101",
    end_date="20240131"
)
print("\nIndex Daily Data (Shanghai Composite):")
print(index_data.head())


# ==================== MACRO DATA ====================

# GDP data
gdp = wrapper.get_macro_china_gdp()
print("\nChina GDP (latest):")
print(gdp.tail())

# CPI data
cpi = wrapper.get_macro_china_cpi()
print("\nChina CPI (latest):")
print(cpi.tail())

# PMI data
pmi = wrapper.get_macro_china_pmi()
print("\nChina PMI (latest):")
print(pmi.tail())


# ==================== FUND DATA ====================

# Get all fund information
all_funds = wrapper.get_fund_info()
print(f"\nTotal funds available: {len(all_funds)}")

# Get real-time fund quotes
fund_daily = wrapper.get_fund_daily()
print("\nTop 10 Funds by NAV:")
print(fund_daily[['基金代码', '基金名称', '单位净值']].head(10))


# ==================== BOND DATA ====================

# Shanghai-Shenzhen bond data
bond_data = wrapper.get_bond_zh_hs(
    start_date="20240101",
    end_date="20240131"
)
print("\nBond Market Data:")
print(bond_data.head())


# ==================== ADVANCED FEATURES ====================

# List all available methods
all_methods = wrapper.get_available_functions()
print(f"\nAvailable methods ({len(all_methods)} total):")
for method in all_methods[:5]:
    print(f"  - {method}")

# Use retry mechanism for reliability
def fetch_with_retry():
    try:
        data = wrapper.retry_fetch(
            wrapper.get_stock_daily,
            "000001",
            max_retries=3
        )
        return data
    except Exception as e:
        print(f"Failed after retries: {e}")

# Error handling
from tradelab.data.sources.akshare import ValidationError

try:
    wrapper.get_stock_daily("invalid_code")
except ValidationError as e:
    print(f"\nValidation Error: {e}")

try:
    wrapper.get_stock_daily("000001", start_date="invalid_date")
except ValidationError as e:
    print(f"Validation Error: {e}")


# ==================== TIPS & TRICKS ====================

"""
1. Date Format: Always use YYYYMMDD (e.g., 20240115 for Jan 15, 2024)

2. Stock Codes:
   - A-share Shanghai: 600000+
   - A-share Shenzhen: 000000-003999
   - Beijing Stock Exchange: 830000-889999

3. Common Futures Symbols:
   - RB: Rebar (螺纹钢)
   - IF: CSI 300 Index (沪深300)
   - IC: CSI 500 Index (中证500)
   - I: Iron Ore (铁矿石)
   - A: Soybean (豆油)

4. Index Codes:
   - 000001: Shanghai Composite
   - 399001: Shenzhen Component
   - 000300: CSI 300
   - 000905: CSI 500

5. Configuration:
   - Adjust REQUEST_TIMEOUT for slower connections
   - Increase MAX_RETRIES for unstable networks
   - Enable CACHE_EXPIRY for frequently accessed data

6. Error Handling:
   - Always catch ValidationError for input validation
   - Catch DataFetchError for network/server issues
   - Use logging to debug issues
"""

# ==================== DATA ANALYSIS EXAMPLE ====================

# Example: Calculate returns
def calculate_returns(df):
    """Calculate daily returns from price data"""
    import pandas as pd
    if '收盘价' in df.columns:
        df = df.sort_values('日期')
        df['收益率'] = df['收盘价'].pct_change()
        return df
    return df

stock_data = wrapper.get_stock_daily("000001", start_date="20240101", end_date="20240131")
stock_data_with_returns = calculate_returns(stock_data)
print("\nDaily Returns Analysis:")
print(stock_data_with_returns[['日期', '收盘价', '收益率']].head(10))

# Example: Compare multiple stocks
def compare_stocks(codes, metric='收盘价'):
    """Compare multiple stocks"""
    import pandas as pd
    results = []
    for code in codes:
        try:
            df = wrapper.get_stock_daily(code, start_date="20240101", end_date="20240131")
            if not df.empty:
                results.append({
                    'stock': code,
                    'latest_price': df.iloc[-1][metric],
                    'avg_price': df[metric].mean()
                })
        except Exception as e:
            print(f"Error fetching {code}: {e}")
    return pd.DataFrame(results)

comparison = compare_stocks(['000001', '600000', '000858'])
print("\nStock Comparison:")
print(comparison)


# ==================== EXPORT DATA ====================

# Save to CSV
stock_data.to_csv("stock_data.csv", index=False, encoding="utf-8-sig")
print("\nData saved to stock_data.csv")

# Save to Excel (requires openpyxl)
# stock_data.to_excel("stock_data.xlsx", index=False)

# Convert to JSON
print("\nJSON sample:")
print(stock_data.head(1).to_json(orient='records', force_ascii=False))


print("\n" + "="*50)
print("Quick Start Guide Complete!")
print("For more info, see README.md or examples.py")
print("="*50)
