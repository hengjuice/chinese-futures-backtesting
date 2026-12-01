"""Chinese futures symbols: product code + YYMM delivery month, e.g. "M2505"."""

from __future__ import annotations

from datetime import date


def parse_symbol(symbol: str) -> tuple[str, int]:
    """'M2405' -> ('M', 2405). Splits the product code from the YYMM digits."""
    i = 0
    while i < len(symbol) and symbol[i].isalpha():
        i += 1
    if i == 0 or not symbol[i:].isdigit() or len(symbol[i:]) != 4:
        raise ValueError(f"not a product+YYMM contract symbol: {symbol!r}")
    return symbol[:i], int(symbol[i:])


def delivery_month(symbol: str) -> tuple[int, int]:
    """'M2405' -> (2024, 5)."""
    _, yymm = parse_symbol(symbol)
    return 2000 + yymm // 100, yymm % 100


def candidate_symbols(product: str, start: date, end: date) -> list[str]:
    """Every delivery month of `product` that could have traded in [start, end].

    Contracts list up to about a year before delivery, so the window is padded
    by a year on each side.
    """
    return [
        f"{product}{y % 100:02d}{m:02d}"
        for y in range(start.year - 1, end.year + 2)
        for m in range(1, 13)
    ]
