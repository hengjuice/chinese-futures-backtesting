# BLPAPI Wrapper

A user-friendly Python wrapper around Bloomberg's [blpapi](https://www.bloomberg.com/professional/support/api-library/) SDK.

Built parallel to [`data/aks`](../aks/) — same configure/exceptions/utils/wrapper layout — but designed around how blpapi actually works (Session lifecycle, services, request/response event loop).

## Prerequisites

1. **Bloomberg entitlement**: a running Bloomberg Terminal (Desktop API), Server API, or B-Pipe.
2. **bbcomm**: for Desktop API, the `bbcomm` process must be running locally.
3. **blpapi Python SDK**: installable from Bloomberg's repository:
   ```bash
   pip install --index-url=https://blpapi.bloomberg.com/repository/releases/python/simple/ blpapi
   ```
   You also need the C++ SDK on your machine — see Bloomberg's API Library page.
4. `pandas`, `loguru` (already used by [`data/aks`](../aks/)).

## Quick Start

```python
from tradelab.data.sources.bloomberg import BlapiWrapper

# Session is started by the context manager
with BlapiWrapper() as bbg:
    df = bbg.get_reference_data(
        ["AAPL US Equity", "MSFT US Equity"],
        ["PX_LAST", "NAME", "CRNCY"],
    )
    print(df)
```

## Methods

### Reference Data
Point-in-time field values.
```python
bbg.get_reference_data(
    securities=["AAPL US Equity"],
    fields=["PX_LAST", "VOLUME"],
    overrides={"EQY_FUND_CRNCY": "USD"},
)
```

### Historical Data
Periodic time series (DAILY / WEEKLY / MONTHLY / QUARTERLY / YEARLY).
```python
bbg.get_historical_data(
    securities=["AAPL US Equity", "MSFT US Equity"],
    fields=["PX_LAST", "PX_VOLUME"],
    start_date="2024-01-01",
    end_date="2024-12-31",
    periodicity="DAILY",
)
```

### Intraday Bars
OHLCV bars at minute granularity (1..1440) for one security.
```python
from datetime import datetime
bbg.get_intraday_bars(
    security="AAPL US Equity",
    start_dt=datetime(2024, 6, 3, 13, 30),
    end_dt=datetime(2024, 6, 3, 20, 0),
    event_type="TRADE",
    interval=5,
)
```

### Intraday Ticks
Tick-by-tick data for one security (note: BBG tick history is generally limited to ~140 days).
```python
bbg.get_intraday_ticks(
    security="AAPL US Equity",
    start_dt="2024-06-03 13:30:00",
    end_dt="2024-06-03 20:00:00",
    event_types=["TRADE", "BID", "ASK"],
)
```

## Configuration

```python
from tradelab.data.sources.bloomberg import BlapiWrapper, Config

cfg = Config()
cfg.HOST = "10.0.0.5"      # B-Pipe / SAPI host
cfg.PORT = 8194
cfg.REQUEST_TIMEOUT_MS = 120_000

with BlapiWrapper(cfg) as bbg:
    ...
```

### Available config options

- `HOST`, `PORT` — Bloomberg session endpoint (default `127.0.0.1:8194`)
- `REFDATA_SERVICE`, `MKTDATA_SERVICE` — service names
- `EVENT_TIMEOUT_MS` — single `nextEvent()` poll timeout
- `REQUEST_TIMEOUT_MS` — total wait before giving up on a request
- `MAX_RETRIES`, `RETRY_DELAY` — used by `retry_fetch`
- `LOG_LEVEL`

## Error Handling

```python
from tradelab.data.sources.bloomberg import (
    BlapiWrapper, SessionError, RequestError, ResponseError, ValidationError,
)

try:
    with BlapiWrapper() as bbg:
        df = bbg.get_reference_data("BAD TICKER", ["PX_LAST"])
except SessionError as e:
    ...   # bbcomm down, bad host/port, service open failed
except RequestError as e:
    ...   # send/timeout failures
except ResponseError as e:
    ...   # responseError element returned by Bloomberg
except ValidationError as e:
    ...   # bad inputs (empty securities/fields, bad period, etc.)
```

## Notes / Limitations

- **No subscriptions in v1.** This wrapper covers request/response (`//blp/refdata`). Live `//blp/mktdata` subscriptions need an event handler / async loop and were intentionally left out.
- **Single-security intraday calls.** `IntradayBarRequest` and `IntradayTickRequest` only accept one security per request. Loop manually if you need multiple.
- **Tick history depth.** Bloomberg's tick archive is typically ~140 days. Older intraday ticks aren't retrievable.
- **Authentication.** Defaults assume Desktop API (no auth). For B-Pipe / SAPI, extend `BlapiWrapper.start()` with `SessionOptions.setAuthenticationOptions(...)` and the appropriate identity flow.
