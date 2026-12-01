"""Local cache of daily bars, one Parquet file per contract.

Each contract is downloaded once and then kept up to date:

- A contract whose delivery month had already passed at the last download
  is final. It is never downloaded again.
- A live contract is downloaded again when a newer trading day has settled.
- A symbol Sina says was never listed is remembered too. Expired ones are
  final; future ones are checked again each new trading day, since they may
  list later.

Failed downloads are never cached and never hidden: they are listed in the
FetchReport, and `strict=True` (the default) raises IncompleteDataError.
"""

from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Callable, Iterable

import pandas as pd
from loguru import logger

from .calendar import last_settled_day, trading_days
from .sina import COLUMNS, SinaClient
from .universe import candidate_symbols, delivery_month, parse_symbol

BAR_COLUMNS = ["date", "symbol", *COLUMNS[1:]]
DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[2] / ".cache" / "futures"

OK, NOT_LISTED = "ok", "not_listed"


@dataclass
class FetchReport:
    """What happened to each requested symbol."""

    downloaded: list[str] = field(default_factory=list)
    from_cache: list[str] = field(default_factory=list)
    not_listed: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.failed

    def summary(self) -> str:
        text = (f"{len(self.downloaded)} downloaded, {len(self.from_cache)} from cache, "
                f"{len(self.not_listed)} not listed, {len(self.failed)} failed")
        if self.failed:
            shown = ", ".join(sorted(self.failed)[:10])
            more = f" (+{len(self.failed) - 10} more)" if len(self.failed) > 10 else ""
            text += f": {shown}{more}"
        return text


class IncompleteDataError(RuntimeError):
    """Some contracts couldn't be downloaded. `.report` says which; `.bars` has the rest."""

    def __init__(self, report: FetchReport, bars: pd.DataFrame):
        super().__init__(f"Incomplete data: {report.summary()}. Run again to retry, "
                         f"or pass strict=False to continue without them.")
        self.report = report
        self.bars = bars


class BarStore:
    def __init__(
        self,
        cache_dir: str | Path | None = None,
        fetch: Callable[[str], pd.DataFrame | None] | None = None,
        max_workers: int = 4,
        calendar: list[date] | None = None,
        now: Callable[[], datetime] | None = None,
    ):
        """
        Args:
            cache_dir: where to keep the cache. Defaults to $FUTURES_CACHE_DIR,
                else `.cache/futures` in the repo.
            fetch: symbol -> bars, or None if never listed; raises on failure.
                Defaults to SinaClient().get_bars.
            max_workers: parallel downloads.
            calendar: trading days; defaults to the cached AKShare calendar.
            now: clock, for tests.
        """
        self.cache_dir = Path(cache_dir or os.environ.get("FUTURES_CACHE_DIR") or DEFAULT_CACHE_DIR)
        self._fetch = fetch or SinaClient().get_bars
        self.max_workers = max_workers
        self._calendar = calendar
        self._now = now
        self._manifest_path = self.cache_dir / "manifest.json"
        self._manifest: dict[str, dict[str, str]] = self._read_manifest()

    # ---------------------------------------------------------------- public

    def load_products(
        self, products: Iterable[str], start: str | date, end: str | date, **kwargs
    ) -> tuple[pd.DataFrame, FetchReport]:
        """Bars for every contract of `products` that traded in [start, end]."""
        start, end = _to_date(start), _to_date(end)
        return self.load(candidate_symbols(products, start, end), start, end, **kwargs)

    def load(
        self,
        symbols: Iterable[str],
        start: str | date,
        end: str | date,
        refresh: bool = False,
        strict: bool = True,
    ) -> tuple[pd.DataFrame, FetchReport]:
        """Bars for `symbols` between `start` and `end` (inclusive), plus a report.

        Args:
            refresh: download everything again, ignoring the cache.
            strict: raise IncompleteDataError if any download fails.
        """
        start, end = _to_date(start), _to_date(end)
        symbols = list(dict.fromkeys(symbols))
        settled = self.last_settled_day()
        report = FetchReport()

        to_fetch = [s for s in symbols if refresh or self._needs_fetch(s, settled)]
        fetched = self._download(to_fetch, settled, report)
        attempted = set(to_fetch)

        frames = []
        for s in symbols:
            entry = self._manifest.get(s)
            if s in report.failed or entry is None:
                continue
            if entry["status"] == NOT_LISTED:
                if s not in attempted:
                    report.not_listed.append(s)
                continue
            if s in fetched:
                frames.append(fetched[s])
            else:
                report.from_cache.append(s)
                frames.append(self._read_bars(s))

        bars = _combine(frames, start, end)
        logger.info(f"Bars for {len(symbols)} symbols: {report.summary()}")
        if not report.ok:
            if strict:
                raise IncompleteDataError(report, bars)
            logger.warning(f"Continuing without {len(report.failed)} contracts: {report.summary()}")
        return bars, report

    def last_settled_day(self) -> date:
        if self._calendar is None:
            self._calendar = trading_days(self.cache_dir)
        now = self._now() if self._now else None
        return last_settled_day(self._calendar, now)

    # --------------------------------------------------------------- internals

    def _needs_fetch(self, symbol: str, settled: date) -> bool:
        entry = self._manifest.get(symbol)
        if entry is None:
            return True
        if entry["status"] == OK and not self._bar_path(symbol).exists():
            return True
        checked = date.fromisoformat(entry["checked"])
        delivery = delivery_month(symbol)
        # Checked after the delivery month ended: nothing can change any more.
        if (checked.year, checked.month) > delivery:
            return False
        return checked < settled

    def _download(self, symbols: list[str], settled: date, report: FetchReport) -> dict[str, pd.DataFrame]:
        fetched: dict[str, pd.DataFrame] = {}
        if not symbols:
            return fetched
        logger.info(f"Downloading {len(symbols)} contracts from Sina ({self.max_workers} at a time)")
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = {pool.submit(self._fetch, s): s for s in symbols}
            for i, fut in enumerate(as_completed(futures), 1):
                s = futures[fut]
                try:
                    df = fut.result()
                except Exception as e:
                    report.failed[s] = f"{type(e).__name__}: {e}"
                    continue
                if df is None:
                    self._manifest[s] = {"status": NOT_LISTED, "checked": settled.isoformat()}
                    report.not_listed.append(s)
                    continue
                df = df[df["date"] <= settled].copy()  # drop an unsettled bar for today
                df.insert(1, "symbol", s)
                self._write_bars(s, df)
                self._manifest[s] = {"status": OK, "checked": settled.isoformat()}
                report.downloaded.append(s)
                fetched[s] = df
                if i % 50 == 0:
                    self._save_manifest()
                    logger.info(f"  {i}/{len(symbols)} done")
        self._save_manifest()
        return fetched

    def _bar_path(self, symbol: str) -> Path:
        product, _ = parse_symbol(symbol)
        return self.cache_dir / "bars" / product / f"{symbol}.parquet"

    def _write_bars(self, symbol: str, df: pd.DataFrame) -> None:
        path = self._bar_path(symbol)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        df.to_parquet(tmp, index=False)
        os.replace(tmp, path)

    def _read_bars(self, symbol: str) -> pd.DataFrame:
        df = pd.read_parquet(self._bar_path(symbol))
        df["date"] = pd.to_datetime(df["date"]).dt.date
        return df

    def _read_manifest(self) -> dict[str, dict[str, str]]:
        if not self._manifest_path.exists():
            return {}
        return json.loads(self._manifest_path.read_text(encoding="utf-8"))

    def _save_manifest(self) -> None:
        self._manifest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._manifest_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._manifest, indent=0, sort_keys=True), encoding="utf-8")
        os.replace(tmp, self._manifest_path)


def _to_date(d: str | date) -> date:
    return d if isinstance(d, date) else pd.to_datetime(d).date()


def _combine(frames: list[pd.DataFrame], start: date, end: date) -> pd.DataFrame:
    if not frames:
        return pd.DataFrame(columns=BAR_COLUMNS)
    out = pd.concat(frames, ignore_index=True)[BAR_COLUMNS]
    out = out[(out["date"] >= start) & (out["date"] <= end)]
    return out.sort_values(["symbol", "date"]).reset_index(drop=True)
