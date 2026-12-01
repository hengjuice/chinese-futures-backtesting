"""tradelab: research, backtesting and (soon) paper trading for futures.

Packages, from the bottom up:

    instruments  what can be traded (futures contracts, later options ...)
    venues       where it trades: products, symbols, calendars (china/ = DCE, ZCE, SHFE, INE, GFEX)
    data         where prices come from (sources/) and the local bar cache
    research     analysis on bar tables: term structure, liquidity, charts
    strategies   trading logic, registered by name
    execution    orders, fills, brokers
    engine       runs a strategy on a feed: backtest or paper trading
"""

__version__ = "0.1.0"
