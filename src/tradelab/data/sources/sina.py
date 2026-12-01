"""Daily bars for one futures contract from Sina, with retries.

This calls the same Sina endpoint as `akshare.futures_zh_daily_sina`, but
handles the responses explicitly. AKShare raises a bare KeyError for a contract
that was never listed, which can't be told apart from Sina changing its format;
treating both as "missing" is how contracts used to disappear silently.

Every call ends in exactly one of:
- a DataFrame of bars,
- None: Sina says the contract was never listed,
- SinaError: no usable answer after all retries.
"""

from __future__ import annotations

import json
import random
import threading
import time
from typing import Callable

import pandas as pd
import requests

from tradelab.instruments import Instrument

from .base import BAR_COLUMNS as COLUMNS

URL = (
    "https://stock2.finance.sina.com.cn/futures/api/jsonp.php/var%20_V21052021_4_12="
    "/InnerFuturesNewService.getDailyKLine"
)
_SINA_FIELDS = {"d": "date", "o": "open", "h": "high", "l": "low",
                "c": "close", "v": "volume", "p": "hold", "s": "settle"}
_NUMERIC = COLUMNS[1:]


class SinaError(RuntimeError):
    """Sina didn't return a usable answer."""


def parse_response(text: str) -> pd.DataFrame | None:
    """Turn Sina's JSONP body into bars, or None if the contract was never listed."""
    start, end = text.find("=("), text.rfind(");")
    if start < 0 or end < start:
        raise SinaError(f"unexpected response format: {text[:80]!r}")
    payload = text[start + 2:end].strip()
    if payload == "null":
        return None
    try:
        data = json.loads(payload)
    except json.JSONDecodeError as e:
        raise SinaError(f"invalid JSON in response: {e}") from e
    if not isinstance(data, list):
        raise SinaError(f"expected a list of bars, got {type(data).__name__}")
    if not data:
        return None

    df = pd.DataFrame(data)
    missing = set(_SINA_FIELDS) - set(df.columns)
    if missing:
        raise SinaError(f"response is missing fields {sorted(missing)}")
    df = df.rename(columns=_SINA_FIELDS)[COLUMNS]
    df["date"] = pd.to_datetime(df["date"]).dt.date
    for col in _NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


class _RateLimiter:
    """Spaces request starts at least `min_interval` seconds apart, across threads."""

    def __init__(self, min_interval: float):
        self._interval = min_interval
        self._lock = threading.Lock()
        self._next = 0.0

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            start = max(now, self._next)
            self._next = start + self._interval
        if start > now:
            time.sleep(start - now)


class SinaClient:
    """Daily bars for Chinese futures contracts. Implements HistoricalBarSource.

    Thread-safe. Reuses one connection per thread, which avoids most of the
    slow TLS handshakes that cause timeouts."""

    name = "sina"

    def __init__(
        self,
        retries: int = 5,
        backoff: float = 1.0,
        timeout: tuple[float, float] = (10.0, 20.0),
        min_interval: float = 0.1,
        session_factory: Callable[[], requests.Session] = requests.Session,
        sleep: Callable[[float], None] = time.sleep,
    ):
        if retries < 1:
            raise ValueError("retries must be at least 1")
        self.retries = retries
        self.backoff = backoff
        self.timeout = timeout
        self._limiter = _RateLimiter(min_interval)
        self._session_factory = session_factory
        self._sleep = sleep
        self._local = threading.local()

    def _session(self) -> requests.Session:
        if not hasattr(self._local, "session"):
            self._local.session = self._session_factory()
        return self._local.session

    def get_bars(self, instrument: Instrument) -> pd.DataFrame | None:
        """Bars for `instrument`, None if never listed. Raises SinaError after all retries fail."""
        symbol = instrument.symbol
        params = {"symbol": symbol, "type": "2021_04_12"}
        last_error: Exception | None = None
        for attempt in range(self.retries):
            self._limiter.wait()
            try:
                r = self._session().get(URL, params=params, timeout=self.timeout)
                if r.status_code != 200:
                    raise SinaError(f"HTTP {r.status_code}")
                return parse_response(r.text)
            except (requests.RequestException, SinaError) as e:
                last_error = e
                if attempt < self.retries - 1:
                    # exponential backoff with jitter: ~1s, 2s, 4s, 8s ...
                    self._sleep(self.backoff * 2 ** attempt * (0.5 + random.random()))
        raise SinaError(
            f"{symbol}: no usable response after {self.retries} attempts "
            f"(last error: {type(last_error).__name__}: {last_error})"
        ) from last_error
