"""China exchange trading calendar.

Uses AKShare's Sina trading-day list (the Shanghai Stock Exchange calendar).
The futures exchanges share the same holidays, so it works for futures too.
The list is cached and refreshed weekly; it runs to the end of the current year.
"""

from __future__ import annotations

import bisect
import time
from datetime import date, datetime
from datetime import time as dtime
from pathlib import Path
from typing import Callable
from zoneinfo import ZoneInfo

import pandas as pd
from loguru import logger

from tradelab.config import CACHE_DIR

CHINA_TZ = ZoneInfo("Asia/Shanghai")
# Day session closes at 15:00 and settlement prices follow; by 17:00 the day's bar is final.
SETTLED_AFTER = dtime(17, 0)
CALENDAR_PATH = CACHE_DIR / "calendars" / "china.parquet"
_MAX_AGE_SECONDS = 7 * 24 * 3600


def _load_from_akshare() -> list[date]:
    import akshare as ak

    df = ak.calendar_trade_date_hist_sina()
    return sorted(pd.to_datetime(df["trade_date"]).dt.date)


def trading_days(
    path: Path = CALENDAR_PATH,
    refresh: bool = False,
    loader: Callable[[], list[date]] = _load_from_akshare,
) -> list[date]:
    """All exchange trading days, oldest first."""
    path = Path(path)
    fresh = path.exists() and time.time() - path.stat().st_mtime < _MAX_AGE_SECONDS
    if fresh and not refresh:
        return _read(path)

    try:
        days = sorted(loader())
    except Exception as e:
        if path.exists():
            logger.warning(f"Couldn't refresh the trading calendar ({e}); using the cached copy")
            return _read(path)
        raise
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"trade_date": days}).to_parquet(path, index=False)
    return days


def _read(path: Path) -> list[date]:
    return sorted(pd.to_datetime(pd.read_parquet(path)["trade_date"]).dt.date)


def last_settled_day(days: list[date], now: datetime | None = None) -> date:
    """The most recent trading day whose daily bar is final.

    Today counts only after 17:00 Beijing time; before that, its bar may still change.
    """
    now = (now or datetime.now(CHINA_TZ)).astimezone(CHINA_TZ)
    i = bisect.bisect_right(days, now.date())  # days[:i] are <= today
    if i and days[i - 1] == now.date() and now.time() < SETTLED_AFTER:
        i -= 1
    if i == 0:
        raise ValueError("trading calendar has no days before now")
    return days[i - 1]
