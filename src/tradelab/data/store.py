"""Local cache of daily bars, one Parquet file per instrument.

Works with any HistoricalBarSource and any venue. Each instrument is
downloaded once and then kept up to date:

- A futures contract whose delivery month had already passed at the last
  download is final. It is never downloaded again.
- Anything else is downloaded again once its venue has settled a newer
  trading day.
- Instruments the source says were never listed are remembered too, with
  the same rules.

Failed downloads are never cached and never hidden: they are listed in the
FetchReport, and `strict=True` (the default) raises IncompleteDataError.

Layout: {cache_dir}/bars/{source}/{venue}/{product}/{symbol}.parquet,
plus {cache_dir}/bars/{source}/manifest.json.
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

from tradelab.config import CACHE_DIR
from tradelab.instruments import FutureContract, Instrument
from tradelab.venues import get_venue

from .sources.base import BAR_COLUMNS, HistoricalBarSource

STORE_COLUMNS = ["date", "symbol", *BAR_COLUMNS[1:]]
OK, NOT_LISTED = "ok", "not_listed"


@dataclass
class FetchReport:
    """What happened to each requested instrument (by key, e.g. "DCE:M2505")."""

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
    """Some instruments couldn't be downloaded. `.report` says which; `.bars` has the rest."""

    def __init__(self, report: FetchReport, bars: pd.DataFrame):
        super().__init__(f"Incomplete data: {report.summary()}. Run again to retry, "
                         f"or pass strict=False to continue without them.")
        self.report = report
        self.bars = bars


class BarStore:
    def __init__(
        self,
        source: HistoricalBarSource,
        cache_dir: str | Path | None = None,
        max_workers: int = 4,
        now: Callable[[], datetime] | None = None,
    ):
        """
        Args:
            source: where bars come from, e.g. `SinaClient()`.
            cache_dir: cache root. Defaults to `tradelab.config.CACHE_DIR`.
            max_workers: parallel downloads.
            now: clock, for tests.
        """
        self.source = source
        self.root = Path(cache_dir or CACHE_DIR) / "bars" / source.name
        self.max_workers = max_workers
        self._now = now
        self._manifest_path = self.root / "manifest.json"
        self._manifest: dict[str, dict[str, str]] = self._read_manifest()

    def load(
        self,
        instruments: Iterable[Instrument],
        start: str | date,
        end: str | date,
        refresh: bool = False,
        strict: bool = True,
    ) -> tuple[pd.DataFrame, FetchReport]:
        """Bars for `instruments` between `start` and `end` (inclusive), plus a report.

        Args:
            refresh: download everything again, ignoring the cache.
            strict: raise IncompleteDataError if any download fails.
        """
        start, end = _to_date(start), _to_date(end)
        instruments = list({i.key: i for i in instruments}.values())
        settled = self._settled_days({i.venue for i in instruments})
        report = FetchReport()

        to_fetch = [i for i in instruments if refresh or self._needs_fetch(i, settled[i.venue])]
        fetched = self._download(to_fetch, settled, report)
        attempted = {i.key for i in to_fetch}

        frames = []
        for inst in instruments:
            entry = self._manifest.get(inst.key)
            if inst.key in report.failed or entry is None:
                continue
            if entry["status"] == NOT_LISTED:
                if inst.key not in attempted:
                    report.not_listed.append(inst.key)
                continue
            if inst.key in fetched:
                frames.append(fetched[inst.key])
            else:
                report.from_cache.append(inst.key)
                frames.append(self._read_bars(inst))

        bars = _combine(frames, start, end)
        logger.info(f"Bars for {len(instruments)} instruments from {self.source.name}: {report.summary()}")
        if not report.ok:
            if strict:
                raise IncompleteDataError(report, bars)
            logger.warning(f"Continuing without {len(report.failed)} instruments: {report.summary()}")
        return bars, report

    # --------------------------------------------------------------- internals

    def _settled_days(self, venues: set[str]) -> dict[str, date]:
        now = self._now() if self._now else None
        return {v: get_venue(v).last_settled_day(now) for v in venues}

    def _needs_fetch(self, inst: Instrument, settled: date) -> bool:
        entry = self._manifest.get(inst.key)
        if entry is None:
            return True
        if entry["status"] == OK and not self._bar_path(inst).exists():
            return True
        checked = date.fromisoformat(entry["checked"])
        # A contract checked after its delivery month ended can't change any more.
        if isinstance(inst, FutureContract) and (checked.year, checked.month) > inst.delivery:
            return False
        return checked < settled

    def _download(self, instruments: list[Instrument], settled: dict[str, date],
                  report: FetchReport) -> dict[str, pd.DataFrame]:
        fetched: dict[str, pd.DataFrame] = {}
        if not instruments:
            return fetched
        logger.info(f"Downloading {len(instruments)} instruments from "
                    f"{self.source.name} ({self.max_workers} at a time)")
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = {pool.submit(self.source.get_bars, i): i for i in instruments}
            for n, fut in enumerate(as_completed(futures), 1):
                inst = futures[fut]
                day = settled[inst.venue]
                try:
                    df = fut.result()
                except Exception as e:
                    report.failed[inst.key] = f"{type(e).__name__}: {e}"
                    continue
                if df is None:
                    self._manifest[inst.key] = {"status": NOT_LISTED, "checked": day.isoformat()}
                    report.not_listed.append(inst.key)
                    continue
                df = df[df["date"] <= day].copy()  # drop an unsettled bar for today
                df.insert(1, "symbol", inst.symbol)
                self._write_bars(inst, df)
                self._manifest[inst.key] = {"status": OK, "checked": day.isoformat()}
                report.downloaded.append(inst.key)
                fetched[inst.key] = df
                if n % 50 == 0:
                    self._save_manifest()
                    logger.info(f"  {n}/{len(instruments)} done")
        self._save_manifest()
        return fetched

    def _bar_path(self, inst: Instrument) -> Path:
        group = getattr(inst, "product", "_")
        return self.root / inst.venue / group / f"{inst.symbol}.parquet"

    def _write_bars(self, inst: Instrument, df: pd.DataFrame) -> None:
        path = self._bar_path(inst)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        df.to_parquet(tmp, index=False)
        os.replace(tmp, path)

    def _read_bars(self, inst: Instrument) -> pd.DataFrame:
        df = pd.read_parquet(self._bar_path(inst))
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
        return pd.DataFrame(columns=STORE_COLUMNS)
    out = pd.concat(frames, ignore_index=True)[STORE_COLUMNS]
    out = out[(out["date"] >= start) & (out["date"] <= end)]
    return out.sort_values(["symbol", "date"]).reset_index(drop=True)
