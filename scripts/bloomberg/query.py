import pandas as pd

from typing import List
from tradelab.data.sources.bloomberg.wrapper import BlapiWrapper

def get_last_price(tickers: List[str]) -> pd.Series:
    """
    Fetch the last price for a list of tickers.

    Args:
        tickers: List of security tickers, e.g. ["CL1 Comdty", "GC1 Comdty"].

    Returns:
        A Series indexed by ticker with the last price as values.
    """
    with BlapiWrapper() as bbg:
        last_prices = bbg.get_reference_data(tickers, ["PX_LAST"])
        return last_prices["PX_LAST"]

def get_timeseries(tickers: List[str], fields: List[str], start_date: str, end_date: str) -> pd.DataFrame:
    """
    Fetch historical time series data for the specified tickers and fields.

    Args:
        tickers: List of security tickers, e.g. ["CL1 Comdty", "GC1 Comdty"].
        fields: List of field names, e.g. ["PX_LAST", "OPEN_INT"].
        start_date: Start date in YYYY-MM-DD format.
        end_date: End date in YYYY-MM-DD format.

    Returns:
        A DataFrame with a MultiIndex (ticker, date) and columns for each field.
    """
    with BlapiWrapper() as bbg:
        df = bbg.get_historical_data(tickers, fields, start_date, end_date)
        return df
    
def get_reference_data(tickers: List[str], fields: List[str]) -> pd.DataFrame:
    """
    Fetch reference data for the specified tickers and fields.

    Args:
        tickers: List of security tickers, e.g. ["CL1 Comdty", "GC1 Comdty"].
        fields: List of field names, e.g. ["PX_LAST", "OPEN_INT"].

    Returns:
        A DataFrame indexed by ticker with columns for each field.
    """
    with BlapiWrapper() as bbg:
        df = bbg.get_reference_data(tickers, fields)
        return df