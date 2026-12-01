"""Delivery-month liquidity heatmaps for every Chinese futures exchange.

    uv run python scripts/liquidity_charts.py --start 2021-01-01 --end 2025-12-31

Saves one PNG per exchange to outputs/liquidity_charts/.
"""

from __future__ import annotations

import argparse
import time
from datetime import date

from tradelab.config import OUTPUT_DIR
from tradelab.data import load_bars
from tradelab.research.liquidity import plot_delivery_month_shares
from tradelab.venues.china import EXCHANGES


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--start", default="2021-01-01")
    parser.add_argument("--end", default=date.today().isoformat())
    parser.add_argument("--exchanges", nargs="+", default=list(EXCHANGES), choices=list(EXCHANGES))
    args = parser.parse_args()

    savedir = OUTPUT_DIR / "liquidity_charts"
    savedir.mkdir(parents=True, exist_ok=True)

    for exchange in args.exchanges:
        products = EXCHANGES[exchange]
        print(f"\n=== {exchange} ({len(products)} products) ===")
        t0 = time.time()
        bars = load_bars(products, args.start, args.end)
        print(f"  loaded {len(bars):,} bars in {time.time() - t0:.1f}s")
        if bars.empty:
            print(f"  [{exchange}] no bars, skipping")
            continue
        plot_delivery_month_shares(
            bars,
            name_map=products,
            exchange_label=exchange,
            savepath=str(savedir / f"{exchange}_delivery_month_shares.png"),
        )


if __name__ == "__main__":
    main()
