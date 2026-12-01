"""
Bloomberg futures symbol constructor for Chinese exchange products.

Rolling tenor  →  {prefix}{n} {suffix}              e.g. AA1 Comdty, IF2 Index
Fixed tenor    →  {prefix}{month_code}{year} {suffix} e.g. AAU26 Comdty

Bloomberg month codes
---------------------
F=Jan  G=Feb  H=Mar  J=Apr  K=May  M=Jun
N=Jul  Q=Aug  U=Sep  V=Oct  X=Nov  Z=Dec

Year format
-----------
Always uses the last 2 digits of the year (e.g. "26" for 2026).
"""

from __future__ import annotations

from datetime import date
from typing import List

# Bloomberg month codes
MONTH_CODES: dict[int, str] = {
    1:  "F",
    2:  "G",
    3:  "H",
    4:  "J",
    5:  "K",
    6:  "M",
    7:  "N",
    8:  "Q",
    9:  "U",
    10: "V",
    11: "X",
    12: "Z",
}

# CFFEX equity-index prefixes use "Index" suffix; everything else is "Comdty"
_INDEX_PREFIXES = frozenset({"IF", "IC", "IH", "IM"})


class SymbolConstructor:
    """
    Constructs Bloomberg futures ticker symbols for a single product prefix.

    Usage
    -----
    sc = SymbolConstructor("AA")
    sc.rolling_tenor(1)          # "AA1 Comdty"
    sc.rolling_tenors(3)         # ["AA1 Comdty", "AA2 Comdty", "AA3 Comdty"]
    sc.fixed_tenor(2026, 9)      # "AAU26 Comdty"
    sc.fixed_tenors(date(2026, 1, 1), date(2026, 12, 1))  # all 2026 months
    """

    def __init__(self, prefix: str) -> None:
        """
        Args:
            prefix: Bloomberg ticker prefix, e.g. "AA", "CU", "IF".
        """
        self.prefix = prefix.upper().strip()
        self.suffix = "Index" if self.prefix in _INDEX_PREFIXES else "Comdty"

    # ------------------------------------------------------------------
    # Rolling tenors
    # ------------------------------------------------------------------

    def rolling_tenor(self, n: int = 1) -> str:
        """
        Return the nth generic (rolling) contract symbol.

        Args:
            n: 1 = front month, 2 = second month, etc.

        Returns:
            e.g. "AA1 Comdty"
        """
        if n < 1:
            raise ValueError(f"n must be >= 1, got {n!r}")
        return f"{self.prefix}{n} {self.suffix}"

    def rolling_tenors(self, count: int = 12) -> List[str]:
        """
        Return the first `count` rolling contract symbols.

        Args:
            count: How many contracts to generate (default 12).

        Returns:
            e.g. ["AA1 Comdty", ..., "AA12 Comdty"]
        """
        if count < 1:
            raise ValueError(f"count must be >= 1, got {count!r}")
        return [self.rolling_tenor(i) for i in range(1, count + 1)]

    # ------------------------------------------------------------------
    # Fixed tenors
    # ------------------------------------------------------------------

    def fixed_tenor(self, year: int, month: int) -> str:
        """
        Return a fixed (expiry-specific) contract symbol.

        Args:
            year:  Full 4-digit year, e.g. 2026.
            month: Month number 1..12.

        Returns:
            e.g. "AAU26 Comdty"
        """
        if month not in MONTH_CODES:
            raise ValueError(f"month must be 1..12, got {month!r}")
        year_str = f"{year % 100:02d}"
        return f"{self.prefix}{MONTH_CODES[month]}{year_str} {self.suffix}"

    def fixed_tenors(self, start: date, end: date) -> List[str]:
        """
        Return fixed-tenor symbols for every calendar month from start to end
        (inclusive, using only the year and month of each date).

        Args:
            start: First contract month.
            end:   Last contract month.

        Returns:
            Ordered list of ticker strings.
        """
        if start > end:
            raise ValueError("start must be <= end")
        symbols: List[str] = []
        y, m = start.year, start.month
        while (y, m) <= (end.year, end.month):
            symbols.append(self.fixed_tenor(y, m))
            m += 1
            if m > 12:
                m = 1
                y += 1
        return symbols

    def __repr__(self) -> str:
        return f"SymbolConstructor(prefix={self.prefix!r}, suffix={self.suffix!r})"
