"""Venues, instruments and the registries."""

from __future__ import annotations

from datetime import date, datetime

import pytest

from tradelab.instruments import AssetClass, FutureContract
from tradelab.strategies import Strategy, get_strategy, register_strategy
from tradelab.venues import all_venues, find_product, get_venue
from tradelab.venues.china import CHINA_TZ, candidate_symbols, last_settled_day, parse_symbol


def test_all_chinese_exchanges_are_registered():
    assert [v.code for v in all_venues()] == ["DCE", "ZCE", "SHFE", "INE", "GFEX", "CFFEX"]
    assert get_venue("DCE").products["M"].name == "Soybean Meal"
    with pytest.raises(KeyError):
        get_venue("CME")


def test_product_codes_are_unique_across_venues():
    codes = [c for v in all_venues() for c in v.products]
    assert len(codes) == len(set(codes))


def test_find_product():
    assert find_product("I").venue == "DCE"
    assert find_product("IF").venue == "CFFEX"
    with pytest.raises(KeyError):
        find_product("XX")


def test_venue_builds_future_contracts():
    c = get_venue("SHFE").instrument("CU2507")
    assert c == FutureContract(symbol="CU2507", venue="SHFE", product="CU",
                               delivery_year=2025, delivery_month=7)
    assert c.key == "SHFE:CU2507" and c.asset_class is AssetClass.FUTURE
    with pytest.raises(KeyError):
        get_venue("SHFE").instrument("M2505")  # soybean meal is a DCE product


def test_parse_symbol():
    assert parse_symbol("M2405") == ("M", 2405)
    assert parse_symbol("JM2501") == ("JM", 2501)
    for bad in ["M24", "2405", "M24055", "M24AB"]:
        with pytest.raises(ValueError):
            parse_symbol(bad)


def test_candidate_symbols_pad_a_year_each_side():
    syms = candidate_symbols("M", date(2024, 3, 1), date(2024, 6, 30))
    assert syms[0] == "M2301" and syms[-1] == "M2512" and len(syms) == 36


def test_last_settled_day_waits_for_the_close():
    days = [date(2025, 1, d) for d in (13, 14, 15, 16, 17)]
    at = lambda d, t: datetime.fromisoformat(f"2025-01-{d}T{t}").replace(tzinfo=CHINA_TZ)
    assert last_settled_day(days, at(15, "18:00")) == date(2025, 1, 15)
    assert last_settled_day(days, at(15, "10:00")) == date(2025, 1, 14)
    assert last_settled_day(days, at(18, "12:00")) == date(2025, 1, 17)  # Saturday


def test_strategy_registry():
    @register_strategy
    class Hold(Strategy):
        name = "test_hold"
        products = ("M",)

        def on_bar(self, ctx):
            ctx.order_target("M2505", 1)

    assert get_strategy("test_hold") is Hold
    with pytest.raises(ValueError):
        register_strategy(Hold)
    with pytest.raises(KeyError):
        get_strategy("nope")
