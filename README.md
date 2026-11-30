# 🇨🇳 Chinese Futures Backtesting

Research toolkit, in the process of becoming a backtester, for **delta-one strategies on Chinese commodity futures**. Data comes from free sources (mainly [AKShare](https://akshare.akfamily.xyz/)).

![Python](https://img.shields.io/badge/python-3.14-3776AB?logo=python&logoColor=white)
![uv](https://img.shields.io/badge/managed%20with-uv-DE5FE9)
![Status](https://img.shields.io/badge/status-work%20in%20progress-orange)

> [!NOTE]
> **Where things stand:** the data and research layer works. You can discover every contract on five exchanges, pull daily bars, build rolling-tenor panels and chart liquidity. The backtesting engine itself is next. See the [Roadmap](#%EF%B8%8F-roadmap).

---

## 📑 Contents

- [What it does](#-what-it-does)
- [Architecture](#%EF%B8%8F-architecture)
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
| 🔎 | **Contract discovery**: find every contract that actually traded in a date window, on DCE, SHFE, ZCE, INE and GFEX | [`dce_analysis.py`](dce_analysis.py) |
| 📈 | **Daily bars per contract**: open, high, low, close, settle, volume and open interest | [`dce_analysis.py`](dce_analysis.py) |
| 🧱 | **Rolling-tenor panels**: map each date to M1, M2, … M12, ranked by expiry, open interest or volume | `build_rolling_tenor_panel()` |
| 💧 | **Liquidity diagnostics**: which tenors and delivery months hold the open interest and volume | `plot_liquidity_diagnostics()` |
| 🎨 | **Interactive per-contract charts** in Plotly | [`price_series_constructor.py`](price_series_constructor.py) |
| 🧮 | **Signal orthogonalisation**: strip out unwanted factors (beta, macro) with regression residuals, Gram-Schmidt or PCA | [`orthogonalisation.py`](orthogonalisation.py) |
| 🏦 | **Broker positioning scraper**: daily top-broker positions from Sina, stored in MongoDB | [`sina_scraper.py`](sina_scraper.py) |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph SRC["🌐 Sources"]
        direction TB
        SINA["Sina via AKShare"]
        FLUXAPI["Onyx Flux"]
        BBG["Bloomberg"]
    end

    subgraph CORE["⚙️ Toolkit"]
        direction TB
        DCE["dce_analysis"]
        PSC["price_series_constructor"]
        SCR["sina_scraper"]
    end

    subgraph DATA["📦 data/"]
        direction TB
        AKS["aks"]
        FLX["flux"]
        BLP["blapi"]
    end

    subgraph OUT["📊 Outputs"]
        direction TB
        PNG["PNG charts"]
        HTML["HTML charts"]
        DB[("MongoDB")]
    end

    SINA --> DCE
    SINA --> SCR
    SINA --> AKS
    FLUXAPI --> FLX
    BBG -.-> BLP
    DCE --> PSC
    DCE --> PNG
    PSC --> HTML
    SCR --> DB

    classDef optional stroke-dasharray: 5 5
    class BBG,BLP optional
```

**How the layers fit together**

- **`data/`** has one wrapper package per provider. Each follows the same layout: `wrapper.py`, `config.py`, `exceptions.py`, `utils.py`.
- **The toolkit scripts** call Sina through AKShare directly. The `data/` wrappers are general-purpose clients for notebooks and future code.
- **`dce_analysis.py`** is the core. It holds the futures universe (the `EXCHANGES` map), fetches bars, and builds tenor panels. Everything downstream works from its long table of bars.
- **Bloomberg is optional.** The dashed parts need a running Bloomberg Terminal and aren't installed by default.

---

## 🔄 Data workflow

This is what happens when you call `fetch_all_bars()` and then build panels from the result:

```mermaid
flowchart LR
    A["1️⃣ Products<br/>+ dates"] --> B["2️⃣ Candidate<br/>symbols"] --> C["3️⃣ Fetch bars<br/>from Sina"] --> D[("4️⃣ Bars<br/>table")]

    D --> E["🗓️ Contracts by day"]
    D --> F["🧱 Tenor panel"]
    D --> G["💧 Liquidity shares"]
    D --> H["🎨 Contract charts"]
    F -.-> I["🚧 Backtester"]

    classDef todo stroke-dasharray: 5 5
    class I todo
```

1. **Products and dates.** For example `varieties=("I", "M")` from 2024-01-01 to 2024-12-31.
2. **Candidate symbols.** Every product × delivery month (YYMM), padded by a year on each side: `I2401`, `I2402`, …
3. **Fetch bars.** One Sina request per candidate, run in parallel. Contracts that never existed come back empty and are dropped.
4. **Bars table.** One long table with columns `date · symbol · open · high · low · close · settle · volume · hold`.

| Output | Function | What it gives you |
|---|---|---|
| 🗓️ Contracts by day | `tradeable_contracts_by_day()` | date → contracts listed that day |
| 🧱 Tenor panel | `build_rolling_tenor_panel()` | date × product × M1…M12 → contract symbol |
| 💧 Liquidity shares | `liquidity_share_by_tenor()`, `liquidity_share_by_delivery_month()` | Where open interest and volume sit on the curve |
| 🎨 Contract charts | `plot_per_contract_panels()` | Interactive price, OI and volume per contract |

> [!TIP]
> `hold` is Sina's column name for **open interest**. Ranking tenors by open interest (`rank_by="open_interest"`) usually finds the contract the market actually trades, which in China is often not the front month.

---

## 🚀 Quick start

**1. Install** (needs [uv](https://docs.astral.sh/uv/)):

```powershell
git clone https://github.com/hengjuice/chinese-futures-backtesting.git
cd chinese-futures-backtesting
uv sync
```

**2. Pull bars and build a tenor panel:**

```python
from dce_analysis import fetch_all_bars, build_rolling_tenor_panel

# Every soybean meal (M) contract that traded in January 2025
bars = fetch_all_bars("20250101", "20250131", varieties=("M",))

# M1..M3 for each day, ranked by open interest
panel = build_rolling_tenor_panel(bars, max_tenor=3, rank_by="open_interest")
print(panel.tail())
```

```text
product         M
tenor          M1     M2     M3
date
2025-01-23  M2505  M2509  M2503
2025-01-24  M2505  M2509  M2503
2025-01-27  M2505  M2509  M2507
```

**3. Make the charts:**

```powershell
uv run python dce_analysis.py               # delivery-month liquidity charts for all 5 exchanges → liquidity_charts/
uv run python price_series_constructor.py   # interactive per-contract panels → M_per_contract_panels.html
```

> [!WARNING]
> Both scripts download several years of data, one contract at a time. Expect them to take a while.

<details>
<summary><b>Optional extras</b></summary>

| Extra | Setup |
|---|---|
| **Flux API** | Create a `.env` file containing `FLUX_API_KEY=...` (git ignores it) |
| **Bloomberg** | `uv sync --group bloomberg`, plus a running Terminal (bbcomm) |
| **Broker scraper** | A reachable MongoDB instance for `sina_scraper.py` |

</details>

---

## 🗄️ Data sources

| Source | Used by | What you get | Status |
|---|---|---|---|
| **Sina via AKShare** (`futures_zh_daily_sina`) | `dce_analysis.py` | Daily bars for each live or expired contract | ✅ Main source |
| **Exchange APIs via AKShare** (`get_futures_daily`) | — | Daily bars for a whole exchange | ⚠️ DCE blocks it (HTTP 412) |
| **Sina position rankings** | `sina_scraper.py` | Top-broker long and short positions | ✅ Needs MongoDB |
| **Onyx Flux** | `data.flux` | Products, pricing, tickers, calendars | 🔑 Needs an API key |
| **Bloomberg** | `data.blapi`, `fair_value_downloader.py`, `symbol_checker.py`, `query.py` | Fair-value snapshots, reference data | 💤 Optional (needs a Terminal) |

**Exchanges covered:** DCE 大商所 · SHFE 上期所 · ZCE 郑商所 · INE 上期能源 · GFEX 广期所

---

## 📁 Project layout

```text
.
├── data/                        # 📦 Provider wrappers
│   ├── aks/                     #    AKShare
│   ├── flux/                    #    Onyx Flux API
│   └── blapi/                   #    Bloomberg (optional)
│
├── dce_analysis.py              # ⭐ Futures universe, bar fetching, tenor panels, liquidity
├── price_series_constructor.py  #    Interactive per-contract Plotly charts
├── orthogonalisation.py         #    Factor-neutralisation examples
├── sina_scraper.py              #    Daily broker-position scraper → MongoDB
│
├── chinese_symbols.py           # 🔤 Bloomberg ticker prefixes per product
├── symbol_constructor.py        #    Build Bloomberg tickers (AA1 Comdty, AAU26 Comdty)
├── symbol_checker.py            #    Check tickers against Bloomberg
├── fair_value_downloader.py     #    Bloomberg fair-value snapshots per contract
├── query.py                     #    Small Bloomberg query helpers
│
├── liquidity_charts/            # 📊 Generated charts
├── *.ipynb                      # 📓 Exploration notebooks
└── pyproject.toml / uv.lock     # 📌 Dependencies
```

---

## 🗺️ Roadmap

The target pipeline. 🟨 = partly built · dashed = still to build.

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

    classDef partial fill:#fff3cd,stroke:#d39e00,color:#664d03
    classDef todo stroke-dasharray: 5 5
    class U,R partial
    class S,SIG,P,X,REP todo
```

- [x] Contract discovery and daily bars for 5 exchanges
- [x] Rolling-tenor panels (by expiry, open interest or volume)
- [x] Liquidity diagnostics
- [ ] Reliable downloads: retries, and report failures instead of skipping them
- [ ] Local Parquet cache with incremental updates
- [ ] Contract specs: multiplier, tick size, fees, margin, price limits
- [ ] Continuous price series with roll rules and price adjustment
- [ ] Strategy interface and vectorised backtest engine
- [ ] Cost model: fees, slippage, limit-up and limit-down days
- [ ] Performance reports and per-product attribution
- [ ] Example strategies: term-structure carry, time-series momentum, cross-sectional momentum

---

## ⚠️ Known limitations

- **The parallel download can silently drop contracts.** `fetch_all_bars` treats any request error as "this contract doesn't exist," so data Sina refuses under load goes missing without a warning. This has to be fixed before running real backtests.
- **AKShare scrapes public websites.** Its endpoints can change or break without notice. DCE's own endpoint already has.
- **Daily data only** for full history. Sina's intraday bars only go back a short time.
- **Sessions:** a daily bar includes the previous evening's night session, which matters for strategies that trade at the open.
