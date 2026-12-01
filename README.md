# 🇨🇳 Chinese Futures Backtesting

Research, backtesting and (soon) paper trading for **Chinese futures**, built as one modular Python package: `tradelab`. Data comes from free sources (mainly Sina, through [AKShare](https://akshare.akfamily.xyz/)).

![Python](https://img.shields.io/badge/python-3.14-3776AB?logo=python&logoColor=white)
![uv](https://img.shields.io/badge/managed%20with-uv-DE5FE9)
![Status](https://img.shields.io/badge/status-work%20in%20progress-orange)

> [!NOTE]
> **Where things stand:** the data and research layers work. You can load daily bars for every contract on six exchanges, build rolling-tenor panels and chart liquidity. Strategies, execution and the engine have their interfaces in place; the backtest loop is next. See the [Roadmap](#%EF%B8%8F-roadmap).

---

## 📑 Contents

- [What it does](#-what-it-does)
- [Architecture](#%EF%B8%8F-architecture)
- [Extending it](#-extending-it)
- [Data workflow](#-data-workflow)
- [Quick start](#-quick-start)
- [Data sources](#%EF%B8%8F-data-sources)
- [Project layout](#-project-layout)
- [Roadmap](#%EF%B8%8F-roadmap)
- [Known limitations](#%EF%B8%8F-known-limitations)

---

## ✨ What it does

| | Capability | Where |
|---|---|---|
| 🏛️ | **Six exchanges**: DCE, ZCE, SHFE, INE, GFEX (commodities) and CFFEX (equity index and government bonds), 79 products | [`venues/china/`](src/tradelab/venues/china/) |
| 📈 | **Daily bars for every contract**, live or expired: open, high, low, close, settle, volume, open interest | [`data/`](src/tradelab/data/) |
| 💾 | **Local cache with reliable downloads**: retries, a report of anything that failed, and only new data downloaded on later runs | [`data/store.py`](src/tradelab/data/store.py) |
| 🧱 | **Rolling-tenor panels**: map each date to M1, M2, … ranked by expiry, open interest or volume | [`research/term_structure.py`](src/tradelab/research/term_structure.py) |
| 💧 | **Liquidity diagnostics**: which tenors and delivery months hold the open interest and volume | [`research/liquidity.py`](src/tradelab/research/liquidity.py) |
| 🎨 | **Interactive per-contract charts** in Plotly | [`research/charts.py`](src/tradelab/research/charts.py) |
| 🧮 | **Signal orthogonalisation**: strip unwanted factors (beta, macro) out of a signal | [`research/orthogonalisation.py`](src/tradelab/research/orthogonalisation.py) |

---

## 🏗️ Architecture

`tradelab` is built in layers. Each layer only uses the layers below it, so you can add to one without touching the others.

```mermaid
flowchart TB
    subgraph RUN["▶️ Entry points"]
        direction LR
        SC["scripts/"]
        NB["notebooks/"]
    end

    subgraph USE["🧠 Use the data"]
        direction LR
        RES["research<br/>tenors · liquidity · charts"]
        ENG["engine<br/>backtest · paper"]
        STR["strategies"]
        EXE["execution<br/>orders · broker"]
        ENG --> STR
        ENG --> EXE
    end

    subgraph DATA["💾 data"]
        direction LR
        SRC["sources<br/>sina · akshare · flux · bloomberg"] --> STORE["store<br/>Parquet cache"]
    end

    subgraph BASE["🧱 Foundations"]
        direction LR
        VEN["venues<br/>DCE · ZCE · SHFE · INE · GFEX · CFFEX"] --> INS["instruments<br/>futures"]
    end

    RUN --> USE
    USE --> DATA
    DATA --> BASE

    classDef planned stroke-dasharray: 5 5
    class ENG,STR,EXE planned
```

Dashed boxes have their interfaces defined but no implementation yet.

| Layer | Package | Responsibility |
|---|---|---|
| 🧱 | `instruments` | **What** can be traded. A `FutureContract` today; options or spot later. |
| 🧱 | `venues` | **Where** it trades: products, symbol rules, trading calendar. One subpackage per market. |
| 💾 | `data.sources` | **Where prices come from.** Separate from venues: one source can cover many venues. |
| 💾 | `data.store` | Caches bars from any source, one Parquet file per contract. |
| 🧠 | `research` | Analysis on the bar table: term structure, liquidity, charts. |
| 🧠 | `strategies` | Trading logic. A strategy only says what positions it wants. |
| 🧠 | `execution` | Orders, fills and the `Broker` interface. |
| 🧠 | `engine` | Runs a strategy: a **historical** feed makes a backtest, a **live** feed makes paper trading. |

The key design choice: **a strategy never fetches data or places orders itself.** The engine gives it a context with history and an `order_target()` method. So the same strategy code runs in a backtest and in paper trading.

---

## 🧩 Extending it

| I want to… | Do this |
|---|---|
| **Add a product** on a Chinese exchange | Add one line to [`venues/china/products.py`](src/tradelab/venues/china/products.py) |
| **Add a Chinese exchange** | Add its products to `products.py` and its name to [`exchange.py`](src/tradelab/venues/china/exchange.py). It registers itself. |
| **Add a venue** (e.g. CME, SGX) | Create `venues/<market>/`, subclass [`Venue`](src/tradelab/venues/base.py), call `register()` on each instance, and import the subpackage in [`venues/__init__.py`](src/tradelab/venues/__init__.py) |
| **Add an instrument type** (e.g. options) | Add `instruments/<type>.py` with a subclass of [`Instrument`](src/tradelab/instruments/base.py), and build it in that venue's `instrument()` |
| **Add a data source** | Add `data/sources/<name>.py` with a class implementing [`HistoricalBarSource`](src/tradelab/data/sources/base.py) (for backtests) and/or `LiveQuoteSource` (for paper trading). Pass it to `load_bars(..., source=...)`. |
| **Add a strategy** | Add `strategies/<name>.py`, subclass [`Strategy`](src/tradelab/strategies/base.py), and decorate it with `@register_strategy` |

A strategy looks like this:

```python
from tradelab.strategies import Strategy, register_strategy

@register_strategy
class FrontMonthLong(Strategy):
    name = "front_month_long"
    products = ("M",)

    def on_bar(self, ctx):
        today = ctx.history(lookback=1)
        front = today.sort_values("hold").iloc[-1]["symbol"]   # most open interest
        ctx.order_target(front, 1)
```

---

## 🔄 Data workflow

What happens when you call `load_bars()`:

```mermaid
flowchart LR
    A["1️⃣ Products<br/>+ dates"] --> B["2️⃣ Candidate<br/>contracts"] --> C["3️⃣ Cache, or<br/>source if stale"] --> D[("4️⃣ Bars<br/>table")]

    D --> E["🗓️ Contracts by day"]
    D --> F["🧱 Tenor panel"]
    D --> G["💧 Liquidity shares"]
    D --> H["🎨 Contract charts"]
    F -.-> I["🚧 Backtester"]

    classDef todo stroke-dasharray: 5 5
    class I todo
```

1. **Products and dates.** Product codes like `["I", "M"]`. Each is looked up across all venues.
2. **Candidate contracts.** The venue lists every delivery month that could have traded, padded by a year on each side: `I2401`, `I2402`, …
3. **Cache, or source if stale.** Each contract is read from `.cache/` when possible, and downloaded otherwise (four at a time, with retries):
   - **Expired contracts** are downloaded once, then never again.
   - **Live contracts** are downloaded again once a newer trading day has settled (after 17:00 Beijing time).
   - **Contracts that were never listed** are remembered, so they aren't requested every time.
   - **Failed downloads** are never hidden. `load_bars` raises `IncompleteDataError` naming them; run again to retry, or pass `strict=False` to continue without them.
4. **Bars table.** One long table with columns `date · symbol · open · high · low · close · volume · hold · settle`.

> [!TIP]
> `hold` is Sina's column name for **open interest**. Ranking tenors by open interest (`rank_by="open_interest"`) usually finds the contract the market actually trades, which in China is often not the front month.

---

## 🚀 Quick start

**1. Install** (needs [uv](https://docs.astral.sh/uv/)). This also installs `tradelab` itself, so it can be imported anywhere in the project:

```powershell
git clone https://github.com/hengjuice/chinese-futures-backtesting.git
cd chinese-futures-backtesting
uv sync
```

**2. Load bars and build a tenor panel:**

```python
from tradelab.data import load_bars
from tradelab.research.term_structure import build_rolling_tenor_panel

# Every soybean meal (M) contract that traded in January 2025
bars = load_bars(["M"], "2025-01-01", "2025-01-31")
print(bars.attrs["fetch_report"].summary())

# M1..M3 for each day, ranked by open interest
panel = build_rolling_tenor_panel(bars, max_tenor=3, rank_by="open_interest")
print(panel.tail(3))
```

```text
product         M
tenor          M1     M2     M3
date
2025-01-23  M2505  M2509  M2503
2025-01-24  M2505  M2509  M2503
2025-01-27  M2505  M2509  M2507
```

**3. Make the charts** (saved to `outputs/`):

```powershell
uv run python scripts/liquidity_charts.py --start 2021-01-01             # heatmaps for every exchange
uv run python scripts/contract_panels.py M --start 2021-01-01            # interactive chart for one product
```

> [!WARNING]
> The first run downloads several years of contracts and takes a while. Later runs read from the cache and only fetch what's new.

**4. Run the tests** (offline, no network needed):

```powershell
uv run pytest
```

<details>
<summary><b>Optional extras</b></summary>

| Extra | Setup |
|---|---|
| **Flux API** | Create a `.env` file containing `FLUX_API_KEY=...` (git ignores it) |
| **Bloomberg** | `uv sync --group bloomberg`, plus a running Terminal (bbcomm). Scripts are in `scripts/bloomberg/`. |
| **Broker positions scraper** | A reachable MongoDB instance for `scripts/sina_positions_scraper.py` |
| **Cache location** | Set `TRADELAB_CACHE_DIR` to keep downloaded data somewhere other than `.cache/` |

</details>

---

## 🗄️ Data sources

| Source | Module | What you get | Status |
|---|---|---|---|
| **Sina daily bars** (the endpoint behind AKShare's `futures_zh_daily_sina`) | `data.sources.sina` | Daily bars for each live or expired contract, all six exchanges | ✅ Main source |
| **Sina trading calendar via AKShare** | `venues.china.calendar` | Exchange trading days | ✅ Cached weekly |
| **AKShare** | `data.sources.akshare` | Stocks, futures, indices, macro, funds, bonds | ✅ General wrapper |
| **Exchange APIs via AKShare** (`get_futures_daily`) | — | Daily bars for a whole exchange | ⚠️ DCE blocks it (HTTP 412) |
| **Onyx Flux** | `data.sources.flux` | Products, pricing, tickers, calendars | 🔑 Needs an API key |
| **Bloomberg** | `data.sources.bloomberg` | Fair-value snapshots, reference data | 💤 Optional (needs a Terminal) |

---

## 📁 Project layout

```text
.
├── src/tradelab/                 # 📦 The package
│   ├── instruments/              #    What can be traded (FutureContract)
│   ├── venues/                   #    Where it trades
│   │   └── china/                #      DCE, ZCE, SHFE, INE, GFEX, CFFEX: products, symbols, calendar
│   ├── data/                     #    load_bars() and the Parquet cache (store.py)
│   │   └── sources/              #      sina, akshare, flux, bloomberg
│   ├── research/                 #    term_structure, liquidity, charts, orthogonalisation
│   ├── strategies/               #    Strategy interface + registry (strategies go here)
│   ├── execution/                #    Orders, fills, Broker interface
│   ├── engine/                   #    Backtest / paper-trading loop (interface so far)
│   └── config.py                 #    Cache and output folders
│
├── scripts/                      # ▶️ Command-line tools
│   ├── liquidity_charts.py
│   ├── contract_panels.py
│   ├── sina_positions_scraper.py
│   └── bloomberg/                #    Bloomberg-only tools (need a Terminal)
│
├── notebooks/                    # 📓 Exploration
├── tests/                        # 🧪 Offline tests (uv run pytest)
├── docs/                         # 📚 Extra documentation
├── outputs/                      # 📊 Generated charts (not in git)
├── .cache/                       # 💾 Downloaded data (not in git)
└── pyproject.toml / uv.lock      # 📌 Dependencies and packaging
```

---

## 🗺️ Roadmap

The target pipeline. 🟩 = built · 🟨 = partly built · dashed = still to build.

```mermaid
flowchart TB
    subgraph DATA["Data"]
        direction LR
        U["🌏 Universe<br/>products + specs"] --> S["💾 Data store<br/>cached bars"] --> R["🔁 Continuous series<br/>roll + adjust"]
    end

    subgraph STRAT["Strategy"]
        direction LR
        SIG["📐 Signals<br/>carry · momentum"] --> P["⚖️ Portfolio<br/>sizing · lots"] --> X["🧾 Execution sim<br/>fees · slippage"] --> REP["📊 Reports<br/>PnL · drawdown"]
    end

    DATA --> STRAT

    classDef done fill:#d4edda,stroke:#28a745,color:#155724
    classDef partial fill:#fff3cd,stroke:#d39e00,color:#664d03
    classDef todo stroke-dasharray: 5 5
    class S done
    class U,R partial
    class SIG,P,X,REP todo
```

- [x] Contract discovery and daily bars for 6 exchanges
- [x] Rolling-tenor panels (by expiry, open interest or volume)
- [x] Liquidity diagnostics
- [x] Reliable downloads: retries, and report failures instead of skipping them
- [x] Local Parquet cache with incremental updates
- [x] Modular package: venues, instruments, data sources, strategies, execution, engine
- [ ] Contract specs: multiplier, tick size, fees, margin, price limits
- [ ] Continuous price series with roll rules and price adjustment
- [ ] Backtest engine: historical feed + simulated broker
- [ ] Cost model: fees, slippage, limit-up and limit-down days
- [ ] Performance reports and per-product attribution
- [ ] Example strategies: term-structure carry, time-series momentum, cross-sectional momentum
- [ ] Paper trading: live quote source + the same engine

---

## ⚠️ Known limitations

- **Bars come from one unofficial Sina endpoint.** It can change or break without notice, as DCE's own endpoint already has. If its format changes, downloads fail loudly rather than returning bad data.
- **The cache trusts expired contracts.** If Sina ever corrects old history, the cache won't notice. Pass `refresh=True` to download everything again.
- **Daily data only** for full history. Sina's intraday bars only go back a short time.
- **Sessions:** a daily bar includes the previous evening's night session, which matters for strategies that trade at the open.
