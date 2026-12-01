"""Download per-contract Bloomberg fair-value snapshots for Chinese futures.

Contract universe and lifecycles come from akshare/Sina (`tradelab.data.load_bars`):
for each product we read the daily bars in the window and group them by contract,
which gives the exact set of contracts that actually traded plus each contract's
first and last trade date. Each contract is then mapped to its Bloomberg ticker
via `SINA_TO_BBG` and the FAIR_VALUE_SNAPSHOT_AT_HHMM bundle is requested across
the contract's real trading window (intersected with the user's window).

The 48 snapshot columns are unpivoted into a 30-minute datetime index and saved
as `{savedir}/{Product English Name}/{ticker}.csv`.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, time
from typing import Iterable

import pandas as pd

from tradelab.data.sources.bloomberg.fields import FAIR_VALUE_SNAPSHOT_FIELDS
from tradelab.data.sources.bloomberg.wrapper import BlapiWrapper
from tradelab.data import load_bars
from tradelab.venues.china import parse_symbol as _parse_symbol

# CME / BBG month codes: F=Jan ... Z=Dec
MONTH_CODES = "FGHJKMNQUVXZ"
SNAPSHOT_RE = re.compile(r"FAIR_VALUE_SNAPSHOT_AT_(\d{2})(\d{2})$")


# Sina variety code -> (BBG prefix, English product name, BBG yellow-key suffix).
# Curated against `chinese_symbols.py` (English name -> BBG prefix) and
# `dce_analysis.EXCHANGES` (Sina code -> English name). Add/edit entries as
# new products list.
SINA_TO_BBG: dict[str, tuple[str, str, str]] = {
    # DCE
    "A":  ("AK",  "Soybean No.1",         "Comdty"),
    "B":  ("BP",  "Soybean No.2",         "Comdty"),
    "M":  ("AE",  "Soybean Meal",         "Comdty"),
    "Y":  ("SH",  "Soybean Oil",          "Comdty"),
    "P":  ("PAL", "RBD Palm Olein",       "Comdty"),
    "C":  ("AC",  "Corn",                 "Comdty"),
    "CS": ("DCS", "Corn Starch",          "Comdty"),
    "JD": ("DCE", "Egg",                  "Comdty"),
    "L":  ("POL", "LLDPE",                "Comdty"),
    "V":  ("PVC", "PVC",                  "Comdty"),
    "PP": ("PYL", "Polypropylene",        "Comdty"),
    "J":  ("KEE", "Coke",                 "Comdty"),
    "JM": ("JM",  "Coking Coal",          "Comdty"),
    "I":  ("IOE", "Iron Ore",             "Comdty"),
    "EG": ("LGE", "Ethylene Glycol",      "Comdty"),
    "EB": ("SYR", "Ethenylbenzene",       "Comdty"),
    "PG": ("PGR", "LPG",                  "Comdty"),
    "LH": ("LHD", "Live Hog",             "Comdty"),
    "RR": ("DPR", "Japonica Rice (DCE)",  "Comdty"),
    "FB": ("FRE", "Fibreboard",           "Comdty"),
    "BB": ("BLC", "Blockboard",           "Comdty"),
    # SHFE
    "CU": ("CU",  "Copper",               "Comdty"),
    "AL": ("AA",  "Aluminum",             "Comdty"),
    "ZN": ("ZNA", "Zinc",                 "Comdty"),
    "PB": ("PBL", "Lead",                 "Comdty"),
    "NI": ("XII", "Nickel",               "Comdty"),
    "SN": ("XOO", "Tin",                  "Comdty"),
    "AU": ("AUA", "Gold",                 "Comdty"),
    "AG": ("SAI", "Silver",               "Comdty"),
    "RB": ("RBT", "Steel Rebar",          "Comdty"),
    "HC": ("ROC", "Hot Rolled Coil",      "Comdty"),
    "WR": ("WRT", "Steel Wire Rod",       "Comdty"),
    "SS": ("ZST", "Stainless Steel",      "Comdty"),
    "FU": ("FO",  "Fuel Oil",             "Comdty"),
    "BU": ("BIT", "Bitumen",              "Comdty"),
    "RU": ("RT",  "Natural Rubber",       "Comdty"),
    "SP": ("KSP", "Woodpulp",             "Comdty"),
    "AO": ("ANO", "Aluminum Oxide",       "Comdty"),
    # ZCE
    "CF": ("VV",  "Cotton",               "Comdty"),
    "SR": ("CB",  "White Sugar",          "Comdty"),
    "TA": ("PT",  "PTA",                  "Comdty"),
    "OI": ("ZRO", "Rapeseed Oil",         "Comdty"),
    "MA": ("ZME", "Methanol",             "Comdty"),
    "FG": ("FGL", "Glass",                "Comdty"),
    "RM": ("ZRR", "Rapeseed Meal",        "Comdty"),
    "SF": ("IRE", "Ferrosilicon",         "Comdty"),
    "SM": ("IMR", "Manganese Silicon",    "Comdty"),
    "CY": ("QCY", "Cotton Yarn",          "Comdty"),
    "ZC": ("TRC", "Thermal Coal",         "Comdty"),
    "AP": ("APW", "Apple",                "Comdty"),
    "CJ": ("JCI", "Dried Jujube",         "Comdty"),
    "UR": ("URI", "Urea",                 "Comdty"),
    "SA": ("ZSY", "Soda Ash",             "Comdty"),
    "PF": ("ZZP", "Polyester Staple",     "Comdty"),
    "PK": ("PKR", "Peanut Kernel",        "Comdty"),
    "RS": ("ZRC", "Rapeseed",             "Comdty"),
    "WH": ("VN",  "Strong Gluten Wheat",  "Comdty"),
    "JR": ("ZVB", "Japonica Rice (ZCE)",  "Comdty"),
    "LR": ("IRL", "Late Indica Rice",     "Comdty"),
    "PM": ("VO",  "Common Wheat",         "Comdty"),
    "RI": ("IRI", "Early Rice",           "Comdty"),
    "SH": ("SHY", "Sodium Hydroxide",     "Comdty"),
    # INE
    "SC": ("SCP", "Crude Oil",            "Comdty"),
    "LU": ("SLS", "Low Sulfur Fuel Oil",  "Comdty"),
    "NR": ("SRB", "TSR 20",               "Comdty"),
    "BC": ("IBC", "Bonded Copper",        "Comdty"),
    "BR": ("BDR", "Butadiene Rubber",     "Comdty"),
    # CFFEX equity index
    "IF": ("IF",  "CSI 300 Index",        "Index"),
    "IC": ("IC",  "CSI 500 Index",        "Index"),
    "IH": ("IH",  "SSE 50 Index",         "Index"),
    "IM": ("IM",  "CSI 1000 Index",       "Index"),
}


def bbg_ticker(prefix: str, year: int, month: int, suffix: str = "Comdty") -> str:
    """Build a BBG futures ticker, e.g. ('AE', 2024, 5) -> 'AEK24 Comdty'."""
    return f"{prefix}{MONTH_CODES[month - 1]}{year % 100:02d} {suffix}"


def _field_to_time(field: str) -> time | None:
    m = SNAPSHOT_RE.match(field)
    if not m:
        return None
    return time(int(m.group(1)), int(m.group(2)))


def unpivot_to_30min(daily_df: pd.DataFrame) -> pd.DataFrame:
    """Daily rows with FAIR_VALUE_SNAPSHOT_AT_HHMM columns -> 30-min datetime index."""
    if daily_df.empty:
        return pd.DataFrame(columns=["fair_value"]).rename_axis("datetime")

    df = daily_df.copy()
    if "date" not in df.columns:
        df = df.reset_index().rename(columns={df.index.name or "index": "date"})
    df["date"] = pd.to_datetime(df["date"])

    snapshot_cols = [c for c in df.columns if SNAPSHOT_RE.match(c)]
    if not snapshot_cols:
        return pd.DataFrame(columns=["fair_value"]).rename_axis("datetime")

    long = df.melt(
        id_vars=["date"], value_vars=snapshot_cols,
        var_name="field", value_name="fair_value",
    ).dropna(subset=["fair_value"])

    times = long["field"].map(_field_to_time)
    long["datetime"] = long["date"].dt.normalize() + pd.to_timedelta(
        times.map(lambda t: t.hour * 3600 + t.minute * 60), unit="s"
    )

    return (
        long[["datetime", "fair_value"]]
        .sort_values("datetime")
        .set_index("datetime")
    )


def discover_contract_lifecycles(
    start_date: str,
    end_date: str,
    sina_codes: Iterable[str],
) -> dict[str, list[tuple[str, str, str]]]:
    """Use akshare/Sina to find every contract of `sina_codes` that traded in [start, end].

    Returns {sina_variety: [(sina_symbol, first_trade_date, last_trade_date), ...]}.
    Dates are in YYYYMMDD strings (BBG-friendly).
    """
    bars = load_bars(sina_codes, start_date, end_date)
    if bars.empty:
        return {}
    bars = bars.copy()
    bars["variety"] = bars["symbol"].map(lambda s: _parse_symbol(s)[0])
    out: dict[str, list[tuple[str, str, str]]] = {}
    for (variety, sym), grp in bars.groupby(["variety", "symbol"]):
        first = pd.to_datetime(grp["date"].min()).strftime("%Y%m%d")
        last = pd.to_datetime(grp["date"].max()).strftime("%Y%m%d")
        out.setdefault(variety, []).append((sym, first, last))
    for v in out:
        out[v].sort(key=lambda t: _parse_symbol(t[0])[1])
    return out


def fetch_and_save_contract(
    bbg: BlapiWrapper,
    ticker: str,
    filename: str,
    start_date: str,
    end_date: str,
) -> int:
    """Fetch FAIR_VALUE_SNAPSHOT fields for one ticker and write CSV.

    Returns the number of (datetime, value) rows written; 0 means BBG returned
    nothing for the window.
    """
    df = bbg.get_historical_data(
        ticker, FAIR_VALUE_SNAPSHOT_FIELDS, start_date, end_date,
        periodicity="DAILY",
    )
    if df.empty:
        return 0
    out = unpivot_to_30min(df)
    if out.empty:
        return 0
    out.to_csv(filename)
    return len(out)


def _intersect_window(
    contract_first: str, contract_last: str, user_start: str, user_end: str,
) -> tuple[str, str] | None:
    lo = max(contract_first, user_start)
    hi = min(contract_last, user_end)
    return (lo, hi) if lo <= hi else None


def download_product(
    bbg: BlapiWrapper,
    product_name: str,
    prefix: str,
    suffix: str,
    contracts: list[tuple[str, str, str]],
    user_start: str,
    user_end: str,
    savedir: str,
    skip_existing: bool = True,
) -> None:
    """For one product, fetch each discovered contract's fair-value history.

    `contracts` is the list of (sina_symbol, first_trade_date, last_trade_date)
    tuples produced by `discover_contract_lifecycles`.
    """
    if not prefix:
        print(f"  [{product_name}] no BBG prefix configured, skipping")
        return
    if not contracts:
        print(f"  [{product_name}] no contracts discovered, skipping")
        return

    product_dir = os.path.join(savedir, product_name)
    os.makedirs(product_dir, exist_ok=True)

    for sina_sym, first, last in contracts:
        window = _intersect_window(first, last, user_start, user_end)
        if window is None:
            continue
        bbg_start, bbg_end = window

        _, yymm = _parse_symbol(sina_sym)
        year, month = 2000 + yymm // 100, yymm % 100
        ticker = bbg_ticker(prefix, year, month, suffix)
        contract_code = ticker.split(" ", 1)[0]
        out_path = os.path.join(product_dir, f"{contract_code}.csv")

        if skip_existing and os.path.exists(out_path):
            continue

        try:
            n = fetch_and_save_contract(bbg, ticker, out_path, bbg_start, bbg_end)
        except Exception as e:
            print(f"  [{product_name}] {ticker}: ERROR {type(e).__name__}: {e}")
            continue

        status = f"{n} rows" if n > 0 else "no BBG data"
        print(f"  [{product_name}] {ticker} ({bbg_start}..{bbg_end}): {status}")


def download_all(
    start_date: str = "20210101",
    end_date: str | None = None,
    savedir: str | None = None,
    only_sina_codes: Iterable[str] | None = None,
    skip_existing: bool = True,
) -> None:
    """Top-level entry: discover contracts via akshare, then fetch BBG fair-value per contract."""
    if savedir is None:
        savedir = os.path.join(os.getcwd(), "fair_value_data")
    end_date = end_date or datetime.today().strftime("%Y%m%d")
    os.makedirs(savedir, exist_ok=True)

    codes = (
        [c for c in SINA_TO_BBG if c in set(only_sina_codes)]
        if only_sina_codes else list(SINA_TO_BBG.keys())
    )
    if not codes:
        print("No matching Sina codes; nothing to do.")
        return

    print(f"Discovering contracts via akshare for {len(codes)} varieties "
          f"({start_date}..{end_date})...")
    lifecycles = discover_contract_lifecycles(start_date, end_date, codes)
    n_contracts = sum(len(v) for v in lifecycles.values())
    print(f"  found {n_contracts} contracts across {len(lifecycles)} varieties\n")

    with BlapiWrapper() as bbg:
        for code in codes:
            prefix, product_name, suffix = SINA_TO_BBG[code]
            contracts = lifecycles.get(code, [])
            print(f"=== {code} -> {product_name} ({prefix}, {suffix}): "
                  f"{len(contracts)} contracts ===")
            download_product(
                bbg=bbg,
                product_name=product_name,
                prefix=prefix,
                suffix=suffix,
                contracts=contracts,
                user_start=start_date,
                user_end=end_date,
                savedir=savedir,
                skip_existing=skip_existing,
            )


if __name__ == "__main__":
    # Smoke-test a single product first; remove `only_sina_codes` to fetch everything.
    sd = pd.to_datetime("2021-01-01").strftime("%Y%m%d")
    
    download_all(
        start_date=sd,
        only_sina_codes=[
            #DCE
            "A", "B", "I", "L", "M", "P", "Y",
            # SHFE
            "BC", "LU", "NI", "NR", "SC",
            #ZCE
            "OI", "PK", "RM", "SR", "TA",
        ],
    )
