"""Offline tests for data.futures: no network, fake Sina, fixed clock."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta

import pandas as pd
import pytest
import requests

from data.futures import (
    BarStore,
    IncompleteDataError,
    SinaClient,
    SinaError,
    candidate_symbols,
    delivery_month,
    last_settled_day,
    parse_symbol,
)
from data.futures.calendar import CHINA_TZ
from data.futures.sina import parse_response

# ------------------------------------------------------------------ helpers

# Weekdays from Dec 2024 to the end of Feb 2025 stand in for the trading calendar.
CALENDAR = [d.date() for d in pd.bdate_range("2024-12-01", "2025-02-28")]


def at(day: str, hhmm: str = "18:00") -> datetime:
    return datetime.fromisoformat(f"{day}T{hhmm}").replace(tzinfo=CHINA_TZ)


def jsonp(payload) -> str:
    body = "null" if payload is None else json.dumps(payload)
    return f"/*<script>location.href='//sina.com';</script>*/\nvar _V21052021_4_12=({body});"


def sina_rows(days: list[date], price: float = 100.0) -> list[dict]:
    return [{"d": d.isoformat(), "o": str(price), "h": str(price + 1), "l": str(price - 1),
             "c": str(price), "v": "10", "p": "500", "s": str(price)} for d in days]


def bars_frame(days: list[date], price: float = 100.0) -> pd.DataFrame:
    return parse_response(jsonp(sina_rows(days, price)))


class FakeSina:
    """symbol -> bars | None | Exception. Records every call."""

    def __init__(self, answers: dict):
        self.answers = answers
        self.calls: list[str] = []

    def __call__(self, symbol: str):
        self.calls.append(symbol)
        answer = self.answers.get(symbol)
        if isinstance(answer, Exception):
            raise answer
        return answer


def make_store(tmp_path, fake, now: datetime) -> BarStore:
    return BarStore(cache_dir=tmp_path, fetch=fake, max_workers=2,
                    calendar=CALENDAR, now=lambda: now)


# ------------------------------------------------------------------ universe

def test_parse_symbol_and_delivery_month():
    assert parse_symbol("M2405") == ("M", 2405)
    assert parse_symbol("JM2501") == ("JM", 2501)
    assert delivery_month("I2509") == (2025, 9)
    for bad in ["M24", "2405", "M24055", "M24AB"]:
        with pytest.raises(ValueError):
            parse_symbol(bad)


def test_candidate_symbols_pad_a_year_each_side():
    syms = candidate_symbols(["M"], date(2024, 3, 1), date(2024, 6, 30))
    assert syms[0] == "M2301" and syms[-1] == "M2512"
    assert len(syms) == 36


# ------------------------------------------------------------------ calendar

def test_last_settled_day_waits_for_the_close():
    assert last_settled_day(CALENDAR, at("2025-01-15", "18:00")) == date(2025, 1, 15)
    assert last_settled_day(CALENDAR, at("2025-01-15", "10:00")) == date(2025, 1, 14)
    # Saturday: the last settled day is Friday
    assert last_settled_day(CALENDAR, at("2025-01-18", "12:00")) == date(2025, 1, 17)


# ------------------------------------------------------------------ sina parsing

def test_parse_response_outcomes():
    assert parse_response(jsonp(None)) is None
    assert parse_response(jsonp([])) is None

    df = parse_response(jsonp(sina_rows([date(2025, 1, 2)])))
    assert list(df.columns) == ["date", "open", "high", "low", "close", "volume", "hold", "settle"]
    assert df.loc[0, "date"] == date(2025, 1, 2)
    assert df.loc[0, "hold"] == 500

    with pytest.raises(SinaError):
        parse_response("<html>blocked</html>")
    with pytest.raises(SinaError):
        parse_response(jsonp([{"d": "2025-01-02"}]))  # fields missing


class FakeResponse:
    def __init__(self, text: str, status: int = 200):
        self.text, self.status_code = text, status


class FlakySession:
    """Fails `failures` times, then answers with `text`."""

    def __init__(self, failures: int, text: str):
        self.failures, self.text, self.calls = failures, text, 0

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        if self.calls <= self.failures:
            raise requests.exceptions.ReadTimeout("slow handshake")
        return FakeResponse(self.text)


def test_client_retries_transient_errors():
    session = FlakySession(failures=2, text=jsonp(sina_rows([date(2025, 1, 2)])))
    client = SinaClient(retries=5, min_interval=0, session_factory=lambda: session, sleep=lambda s: None)
    df = client.get_bars("M2505")
    assert len(df) == 1 and session.calls == 3


def test_client_gives_up_loudly():
    session = FlakySession(failures=99, text="")
    client = SinaClient(retries=3, min_interval=0, session_factory=lambda: session, sleep=lambda s: None)
    with pytest.raises(SinaError, match="after 3 attempts"):
        client.get_bars("M2505")
    assert session.calls == 3


def test_client_retries_http_errors_but_not_not_listed():
    class Session:
        def __init__(self):
            self.responses = [FakeResponse("", 503), FakeResponse(jsonp(None))]

        def get(self, *a, **k):
            return self.responses.pop(0)

    client = SinaClient(retries=3, min_interval=0, session_factory=Session, sleep=lambda s: None)
    assert client.get_bars("M2613") is None


# ------------------------------------------------------------------ store

def test_failed_contract_is_reported_not_dropped(tmp_path):
    days = CALENDAR[:10]
    fake = FakeSina({"M2505": bars_frame(days), "M2509": SinaError("timed out")})
    store = make_store(tmp_path, fake, at("2025-01-15"))

    with pytest.raises(IncompleteDataError) as err:
        store.load(["M2505", "M2509", "M2513"], "2024-12-01", "2025-01-31")
    report = err.value.report
    assert report.failed.keys() == {"M2509"}
    assert report.not_listed == ["M2513"]
    assert set(err.value.bars["symbol"]) == {"M2505"}

    bars, report = store.load(["M2505", "M2509"], "2024-12-01", "2025-01-31", strict=False)
    assert "M2509" in report.failed and set(bars["symbol"]) == {"M2505"}


def test_failures_are_retried_on_the_next_run(tmp_path):
    days = CALENDAR[:10]
    fake = FakeSina({"M2509": SinaError("timed out")})
    make_store(tmp_path, fake, at("2025-01-15")).load(["M2509"], "2024-12-01", "2025-01-31", strict=False)

    fake.answers["M2509"] = bars_frame(days)
    bars, report = make_store(tmp_path, fake, at("2025-01-15")).load(["M2509"], "2024-12-01", "2025-01-31")
    assert report.ok and report.downloaded == ["M2509"] and len(bars) == 10


def test_second_load_same_day_uses_cache(tmp_path):
    fake = FakeSina({"M2505": bars_frame(CALENDAR[:20]), "M2513": None})
    make_store(tmp_path, fake, at("2025-01-15")).load(["M2505", "M2513"], "2024-12-01", "2025-01-31")
    assert len(fake.calls) == 2

    bars, report = make_store(tmp_path, fake, at("2025-01-15")).load(
        ["M2505", "M2513"], "2024-12-01", "2025-01-31")
    assert len(fake.calls) == 2  # nothing downloaded again
    assert report.from_cache == ["M2505"] and report.not_listed == ["M2513"]
    assert len(bars) == 20 and isinstance(bars.loc[0, "date"], date)


def test_live_contract_refreshes_when_a_new_day_settles(tmp_path):
    fake = FakeSina({"M2505": bars_frame(CALENDAR[:20])})
    make_store(tmp_path, fake, at("2025-01-15")).load(["M2505"], "2024-12-01", "2025-01-31")
    make_store(tmp_path, fake, at("2025-01-16", "10:00")).load(["M2505"], "2024-12-01", "2025-01-31")
    assert fake.calls == ["M2505"]  # Jan 16 not settled yet: still cached
    make_store(tmp_path, fake, at("2025-01-16", "18:00")).load(["M2505"], "2024-12-01", "2025-01-31")
    assert fake.calls == ["M2505", "M2505"]


def test_expired_contract_is_never_downloaded_again(tmp_path):
    fake = FakeSina({"M2412": bars_frame(CALENDAR[:10]), "M2411": None})
    make_store(tmp_path, fake, at("2025-01-15")).load(["M2412", "M2411"], "2024-12-01", "2025-01-31")
    later = at("2025-02-27")
    bars, report = make_store(tmp_path, fake, later).load(["M2412", "M2411"], "2024-12-01", "2025-01-31")
    assert sorted(fake.calls) == ["M2411", "M2412"]  # only the first run downloaded
    assert report.from_cache == ["M2412"] and report.not_listed == ["M2411"]


def test_contract_cached_while_live_is_fetched_once_more_after_expiry(tmp_path):
    fake = FakeSina({"M2501": bars_frame(CALENDAR[:20])})
    make_store(tmp_path, fake, at("2025-01-10")).load(["M2501"], "2024-12-01", "2025-01-31")
    make_store(tmp_path, fake, at("2025-02-10")).load(["M2501"], "2024-12-01", "2025-01-31")
    make_store(tmp_path, fake, at("2025-02-20")).load(["M2501"], "2024-12-01", "2025-01-31")
    assert fake.calls == ["M2501", "M2501"]  # once while live, once after expiry, then final


def test_unsettled_bar_for_today_is_not_cached(tmp_path):
    today = date(2025, 1, 15)
    days = [d for d in CALENDAR if d <= today]
    fake = FakeSina({"M2505": bars_frame(days)})
    bars, _ = make_store(tmp_path, fake, at("2025-01-15", "11:00")).load(["M2505"], "2024-12-01", "2025-01-31")
    assert bars["date"].max() == today - timedelta(days=1)


def test_refresh_downloads_everything_again(tmp_path):
    fake = FakeSina({"M2412": bars_frame(CALENDAR[:5])})
    make_store(tmp_path, fake, at("2025-02-20")).load(["M2412"], "2024-12-01", "2025-01-31")
    make_store(tmp_path, fake, at("2025-02-20")).load(["M2412"], "2024-12-01", "2025-01-31", refresh=True)
    assert fake.calls == ["M2412", "M2412"]


def test_date_window_is_applied(tmp_path):
    fake = FakeSina({"M2505": bars_frame(CALENDAR[:40])})
    bars, _ = make_store(tmp_path, fake, at("2025-02-20")).load(["M2505"], "2025-01-06", "2025-01-10")
    assert list(bars["date"]) == [date(2025, 1, d) for d in (6, 7, 8, 9, 10)]
