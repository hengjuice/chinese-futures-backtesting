"""
Example usage of AKShare wrapper
"""

from tradelab.data.sources.akshare import AKShareWrapper
import pandas as pd

# Initialize the wrapper
wrapper = AKShareWrapper()

# Or with custom config
# config = Config()
# config.REQUEST_TIMEOUT = 60
# config.MAX_RETRIES = 5
# wrapper = AKShareWrapper(config=config)


def example_stock_data():
    """Example: Get stock daily data"""
    print("=" * 50)
    print("Example 1: Stock Daily Data")
    print("=" * 50)
    
    # Get daily data for Ping An Bank (000001)
    try:
        df = wrapper.get_stock_daily("000001", start_date="20240101", end_date="20240131")
        print(f"\n{df.head()}")
        print(f"\nShape: {df.shape}")
    except Exception as e:
        print(f"Error: {e}")


def example_search_stock():
    """Example: Search stock by name"""
    print("\n" + "=" * 50)
    print("Example 2: Search Stock by Name")
    print("=" * 50)
    
    try:
        # Search for stocks with "平安" in the name
        df = wrapper.search_stock_by_name("平安")
        print(f"\nFound {len(df)} matches:")
        print(df[['代码', '名称']].head())
    except Exception as e:
        print(f"Error: {e}")


def example_futures_data():
    """Example: Get futures real-time data"""
    print("\n" + "=" * 50)
    print("Example 3: Futures Real-time Data")
    print("=" * 50)
    
    try:
        df = wrapper.get_futures_realtime()
        print(f"\nTop 5 futures:\n{df[['品种', '最新价', '涨跌幅']].head()}")
    except Exception as e:
        print(f"Error: {e}")


def example_index_data():
    """Example: Get index daily data"""
    print("\n" + "=" * 50)
    print("Example 4: Index Daily Data")
    print("=" * 50)
    
    try:
        # 000001: Shanghai Composite Index
        # 399001: Shenzhen Component Index
        df = wrapper.get_index_daily("000001", start_date="20240101", end_date="20240131")
        print(f"\n{df.head()}")
    except Exception as e:
        print(f"Error: {e}")


def example_macro_data():
    """Example: Get macro-economic data"""
    print("\n" + "=" * 50)
    print("Example 5: Macro-economic Data")
    print("=" * 50)
    
    try:
        print("\nChina GDP Data:")
        gdp_df = wrapper.get_macro_china_gdp()
        print(gdp_df.head())
        
        print("\n\nChina CPI Data:")
        cpi_df = wrapper.get_macro_china_cpi()
        print(cpi_df.head())
        
        print("\n\nChina PMI Data:")
        pmi_df = wrapper.get_macro_china_pmi()
        print(pmi_df.head())
    except Exception as e:
        print(f"Error: {e}")


def example_fund_data():
    """Example: Get fund data"""
    print("\n" + "=" * 50)
    print("Example 6: Fund Data")
    print("=" * 50)
    
    try:
        df = wrapper.get_fund_daily()
        print(f"\nFund real-time data (top 5):\n{df[['基金代码', '基金名称', '单位净值', '日增长率']].head()}")
    except Exception as e:
        print(f"Error: {e}")


def example_available_methods():
    """Example: List available methods"""
    print("\n" + "=" * 50)
    print("Example 7: Available Methods")
    print("=" * 50)
    
    methods = wrapper.get_available_functions()
    print(f"\nTotal {len(methods)} methods available:")
    for method in methods:
        print(f"  - {method}")


if __name__ == "__main__":
    print("\n" + "=" * 50)
    print("AKShare Wrapper - Usage Examples")
    print("=" * 50)
    
    # Run examples
    try:
        example_stock_data()
    except ImportError:
        print("\nNote: akshare library not installed. Install with: pip install akshare")
    
    # Uncomment to run more examples
    # example_search_stock()
    # example_futures_data()
    # example_index_data()
    # example_macro_data()
    # example_fund_data()
    # example_available_methods()
