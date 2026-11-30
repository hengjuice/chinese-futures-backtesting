"""The tradeable universe: exchanges, product codes and contract symbols.

Contract symbols follow Sina's convention: product code + YYMM delivery month,
e.g. "M2505" is soybean meal for May 2025 delivery.
"""

from __future__ import annotations

from datetime import date
from typing import Iterable

# Standard futures month codes (F=Jan ... Z=Dec)
MONTH_CODES: dict[str, int] = {
    "F": 1, "G": 2, "H": 3, "J": 4, "K": 5, "M": 6,
    "N": 7, "Q": 8, "U": 9, "V": 10, "X": 11, "Z": 12,
}

# Product code -> English product name, grouped by exchange.
# Includes some delisted products so historical bars don't silently drop.
EXCHANGES: dict[str, dict[str, str]] = {
    "DCE": {
        "A": "Soybean No.1", "B": "Soybean No.2", "M": "Soybean Meal",
        "Y": "Soybean Oil", "P": "Palm Oil", "C": "Corn", "CS": "Corn Starch",
        "JD": "Egg", "L": "LLDPE", "V": "PVC", "PP": "Polypropylene",
        "J": "Coke", "JM": "Coking Coal", "I": "Iron Ore",
        "EG": "Ethylene Glycol", "EB": "Styrene", "PG": "LPG",
        "LH": "Live Hog", "RR": "Japonica Rice", "FB": "Fiberboard",
        "BB": "Plywood",
    },
    "ZCE": {
        "CF": "Cotton", "SR": "Sugar", "TA": "PTA", "OI": "Rapeseed Oil",
        "MA": "Methanol", "FG": "Glass", "RM": "Rapeseed Meal",
        "SF": "Ferrosilicon", "SM": "Manganese Silicon", "CY": "Cotton Yarn",
        "ZC": "Thermal Coal", "AP": "Apple", "CJ": "Red Date",
        "UR": "Urea", "SA": "Soda Ash", "PF": "PTA Short Fiber",
        "PK": "Peanut", "RS": "Rapeseed", "WH": "Strong Wheat",
        "JR": "Japonica Rice", "LR": "Late Indica Rice", "PM": "Common Wheat",
        "RI": "Early Indica Rice", "SH": "Caustic Soda",
    },
    "SHFE": {
        "CU": "Copper", "AL": "Aluminum", "ZN": "Zinc", "PB": "Lead",
        "NI": "Nickel", "SN": "Tin", "AU": "Gold", "AG": "Silver",
        "RB": "Steel Rebar", "HC": "Hot-rolled Coil", "WR": "Wire Rod",
        "SS": "Stainless Steel", "FU": "Fuel Oil", "BU": "Bitumen",
        "RU": "Natural Rubber", "SP": "Paper Pulp", "AO": "Alumina",
        "BR": "Butadiene Rubber",
    },
    "INE": {
        "SC": "Crude Oil", "LU": "Low-Sulfur Fuel Oil", "NR": "TSR20 Rubber",
        "BC": "Intl Copper", "EC": "Container Shipping Index",
    },
    "GFEX": {
        "SI": "Industrial Silicon", "LC": "Lithium Carbonate",
        "PS": "Polysilicon",
    },
}

ALL_PRODUCTS: tuple[str, ...] = tuple(code for products in EXCHANGES.values() for code in products)


def parse_symbol(symbol: str) -> tuple[str, int]:
    """'M2405' -> ('M', 2405). Splits the product code from the YYMM digits."""
    i = 0
    while i < len(symbol) and symbol[i].isalpha():
        i += 1
    if i == 0 or i == len(symbol) or not symbol[i:].isdigit() or len(symbol[i:]) != 4:
        raise ValueError(f"not a product+YYMM contract symbol: {symbol!r}")
    return symbol[:i], int(symbol[i:])


def delivery_month(symbol: str) -> tuple[int, int]:
    """'M2405' -> (2024, 5)."""
    _, yymm = parse_symbol(symbol)
    return 2000 + yymm // 100, yymm % 100


def candidate_symbols(products: Iterable[str], start: date, end: date) -> list[str]:
    """Every product × delivery month that could have traded in [start, end].

    Contracts list up to about a year before delivery, so the window is padded
    by a year on each side. Most candidates won't exist; the fetcher reports
    those as "not listed".
    """
    months = [
        f"{y % 100:02d}{m:02d}"
        for y in range(start.year - 1, end.year + 2)
        for m in range(1, 13)
    ]
    return [f"{p}{yymm}" for p in products for yymm in months]
