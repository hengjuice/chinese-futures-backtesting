"""Offline tests for the bar cache and the Sina client: no network, fake Sina, fixed clock."""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta

import pandas as pd
import pytest
import requests

from tradelab.data import BarStore, IncompleteDataError, SinaClient, SinaError
from tradelab.data.sources.base import HistoricalBarSource
from tradelab.data.sources.sina import parse_response
from tradelab.venues import get_venue
from tradelab.venues.china import CHINA_TZ, ChinaFuturesExchange

# ------------------------------------------------------------------ helpers

# Weekdays from Dec 2024 to the end of Feb 2025 stand in for the trading calendar.
CALENDAR = [d.date() for d in pd.bdate_range("2024-12-01", "2025-02-28")]
DCE = get_venue("DCE")


@pytest.fixture(autouse=True)
def fixed_calendar(monkeypatch):
    monkeypatch.setattr(ChinaFuturesExchange, "_calendar", CALENDAR)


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


def contracts(*symbols: str):
    return [DCE.instrument(s) for s in symbols]


class FakeSource:
    """symbol -> bars | None | Exception. Records every call."""

    name = "fake"

    def __init__(self, answers: dict):
        self.answers = answers
        self.calls: list[str] = []

    def get_bars(self, instrument):
        self.calls.append(instrument.symbol)
        answer = self.answers.get(instrument.symbol)
        if isinstance(answer, Exception):
            raise answer
        return answer


def make_store(tmp_path, source, now: datetime) -> BarStore:
    return BarStore(source, cache_dir=tmp_path, max_workers=2, now=lambda: now)


# ------------------------------------------------------------------ sina parsing

def test_sina_client_is_a_bar_source():
    assert isinstance(SinaClient(), HistoricalBarSource)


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
    df = client.get_bars(DCE.instrument("M2505"))
    assert len(df) == 1 and session.calls == 3


def test_client_gives_up_loudly():
    session = FlakySession(failures=99, text="")
    client = SinaClient(retries=3, min_interval=0, session_factory=lambda: session, sleep=lambda s: None)
    with pytest.raises(SinaError, match="after 3 attempts"):
        client.get_bars(DCE.instrument("M2505"))
    assert session.calls == 3


def test_client_retries_http_errors_but_not_not_listed():
    class Session:
        def __init__(self):
            self.responses = [FakeResponse("", 503), FakeResponse(jsonp(None))]

        def get(self, *a, **k):
            return self.responses.pop(0)

    client = SinaClient(retries=3, min_interval=0, session_factory=Session, sleep=lambda s: None)
    assert client.get_bars(DCE.instrument("M2612")) is None


# ------------------------------------------------------------------ store

def test_failed_contract_is_reported_not_dropped(tmp_path):
    days = CALENDAR[:10]
    src = FakeSource({"M2505": bars_frame(days), "M2509": SinaError("timed out")})
    store = make_store(tmp_path, src, at("2025-01-15"))

    with pytest.raises(IncompleteDataError) as err:
        store.load(contracts("M2505", "M2509", "M2511"), "2024-12-01", "2025-01-31")
    report = err.value.report
    assert report.failed.keys() == {"DCE:M2509"}
    assert report.not_listed == ["DCE:M2511"]
    assert set(err.value.bars["symbol"]) == {"M2505"}

    bars, report = store.load(contracts("M2505", "M2509"), "2024-12-01", "2025-01-31", strict=False)
    assert "DCE:M2509" in report.failed and set(bars["symbol"]) == {"M2505"}


def test_failures_are_retried_on_the_next_run(tmp_path):
    src = FakeSource({"M2509": SinaError("timed out")})
    make_store(tmp_path, src, at("2025-01-15")).load(contracts("M2509"), "2024-12-01", "2025-01-31", strict=False)

    src.answers["M2509"] = bars_frame(CALENDAR[:10])
    bars, report = make_store(tmp_path, src, at("2025-01-15")).load(contracts("M2509"), "2024-12-01", "2025-01-31")
    assert report.ok and report.downloaded == ["DCE:M2509"] and len(bars) == 10


def test_second_load_same_day_uses_cache(tmp_path):
    src = FakeSource({"M2505": bars_frame(CALENDAR[:20]), "M2511": None})
    make_store(tmp_path, src, at("2025-01-15")).load(contracts("M2505", "M2511"), "2024-12-01", "2025-01-31")
    assert len(src.calls) == 2

    bars, report = make_store(tmp_path, src, at("2025-01-15")).load(
        contracts("M2505", "M2511"), "2024-12-01", "2025-01-31")
    assert len(src.calls) == 2  # nothing downloaded again
    assert report.from_cache == ["DCE:M2505"] and report.not_listed == ["DCE:M2511"]
    assert len(bars) == 20 and isinstance(bars.loc[0, "date"], date)


def test_cache_is_kept_per_source(tmp_path):
    a, b = FakeSource({"M2505": bars_frame(CALENDAR[:5])}), FakeSource({"M2505": bars_frame(CALENDAR[:5])})
    b.name = "other"
    make_store(tmp_path, a, at("2025-01-15")).load(contracts("M2505"), "2024-12-01", "2025-01-31")
    make_store(tmp_path, b, at("2025-01-15")).load(contracts("M2505"), "2024-12-01", "2025-01-31")
    assert a.calls == b.calls == ["M2505"]


def test_live_contract_refreshes_when_a_new_day_settles(tmp_path):
    src = FakeSource({"M2505": bars_frame(CALENDAR[:20])})
    make_store(tmp_path, src, at("2025-01-15")).load(contracts("M2505"), "2024-12-01", "2025-01-31")
    make_store(tmp_path, src, at("2025-01-16", "10:00")).load(contracts("M2505"), "2024-12-01", "2025-01-31")
    assert src.calls == ["M2505"]  # Jan 16 not settled yet: still cached
    make_store(tmp_path, src, at("2025-01-16", "18:00")).load(contracts("M2505"), "2024-12-01", "2025-01-31")
    assert src.calls == ["M2505", "M2505"]


def test_expired_contract_is_never_downloaded_again(tmp_path):
    src = FakeSource({"M2412": bars_frame(CALENDAR[:10]), "M2411": None})
    make_store(tmp_path, src, at("2025-01-15")).load(contracts("M2412", "M2411"), "2024-12-01", "2025-01-31")
    bars, report = make_store(tmp_path, src, at("2025-02-27")).load(
        contracts("M2412", "M2411"), "2024-12-01", "2025-01-31")
    assert sorted(src.calls) == ["M2411", "M2412"]  # only the first run downloaded
    assert report.from_cache == ["DCE:M2412"] and report.not_listed == ["DCE:M2411"]


def test_contract_cached_while_live_is_fetched_once_more_after_expiry(tmp_path):
    src = FakeSource({"M2501": bars_frame(CALENDAR[:20])})
    for day in ("2025-01-10", "2025-02-10", "2025-02-20"):
        make_store(tmp_path, src, at(day)).load(contracts("M2501"), "2024-12-01", "2025-01-31")
    assert src.calls == ["M2501", "M2501"]  # once while live, once after expiry, then final


def test_unsettled_bar_for_today_is_not_cached(tmp_path):
    today = date(2025, 1, 15)
    src = FakeSource({"M2505": bars_frame([d for d in CALENDAR if d <= today])})
    bars, _ = make_store(tmp_path, src, at("2025-01-15", "11:00")).load(
        contracts("M2505"), "2024-12-01", "2025-01-31")
    assert bars["date"].max() == today - timedelta(days=1)


def test_refresh_downloads_everything_again(tmp_path):
    src = FakeSource({"M2412": bars_frame(CALENDAR[:5])})
    make_store(tmp_path, src, at("2025-02-20")).load(contracts("M2412"), "2024-12-01", "2025-01-31")
    make_store(tmp_path, src, at("2025-02-20")).load(contracts("M2412"), "2024-12-01", "2025-01-31", refresh=True)
    assert src.calls == ["M2412", "M2412"]


def test_date_window_is_applied(tmp_path):
    src = FakeSource({"M2505": bars_frame(CALENDAR[:40])})
    bars, _ = make_store(tmp_path, src, at("2025-02-20")).load(contracts("M2505"), "2025-01-06", "2025-01-10")
    assert list(bars["date"]) == [date(2025, 1, d) for d in (6, 7, 8, 9, 10)]
