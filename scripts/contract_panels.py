"""Interactive price / open interest / volume chart of every contract of one product.

    uv run python scripts/contract_panels.py M --start 2021-01-01

Saves outputs/{PRODUCT}_per_contract_panels.html.
"""

from __future__ import annotations

import argparse
from datetime import date

from tradelab.config import OUTPUT_DIR
from tradelab.data import load_bars
from tradelab.research.charts import plot_per_contract_panels, resolve_product_name


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("product", help='product code, e.g. "M" or "I"')
    parser.add_argument("--start", default="2021-01-01")
    parser.add_argument("--end", default=date.today().isoformat())
    args = parser.parse_args()

    bars = load_bars([args.product], args.start, args.end)
    print(f"loaded {len(bars):,} bars for {args.product}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plot_per_contract_panels(
        bars,
        product=args.product,
        product_label=resolve_product_name(args.product),
        savepath=str(OUTPUT_DIR / f"{args.product}_per_contract_panels.html"),
    )


if __name__ == "__main__":
    main()
