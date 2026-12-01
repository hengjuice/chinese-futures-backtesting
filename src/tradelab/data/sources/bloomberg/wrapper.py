"""
Main BLPAPI wrapper class providing convenient access to Bloomberg data
"""

from datetime import datetime
from time import sleep
from typing import Any, Dict, List, Optional, Union

import pandas as pd

try:
    import blpapi
except ImportError as _e:  # pragma: no cover
    blpapi = None
    _IMPORT_ERROR = _e
else:
    _IMPORT_ERROR = None

from .config import Config
from .exceptions import (
    RequestError,
    ResponseError,
    SessionError,
    ValidationError,
)
from .utils import (
    DateLike,
    ensure_list,
    get_logger,
    to_bbg_date,
    to_bbg_datetime,
    validate_security,
)


class BlapiWrapper:
    """
    Wrapper around Bloomberg's blpapi Session for Desktop / Server / B-Pipe API.

    Typical usage:

        with BlapiWrapper() as bbg:
            df = bbg.get_reference_data(
                ["AAPL US Equity", "MSFT US Equity"],
                ["PX_LAST", "NAME"],
            )
    """

    def __init__(self, config: Optional[Config] = None):
        if blpapi is None:
            raise ImportError(
                "blpapi is not installed. Install Bloomberg's Python SDK: "
                "https://www.bloomberg.com/professional/support/api-library/ "
                f"(original ImportError: {_IMPORT_ERROR})"
            )
        self.config = config or Config()
        self.logger = get_logger("BlapiWrapper")
        self._session: Optional["blpapi.Session"] = None
        self._opened_services: set = set()

    # ==================== Session Lifecycle ====================

    def start(self) -> None:
        """Start a Bloomberg session and connect to bbcomm/Terminal."""
        if self._session is not None:
            return

        opts = blpapi.SessionOptions()
        opts.setServerHost(self.config.HOST)
        opts.setServerPort(self.config.PORT)

        self.logger.info(
            f"Starting Bloomberg session at {self.config.HOST}:{self.config.PORT}"
        )
        session = blpapi.Session(opts)
        if not session.start():
            raise SessionError(
                f"Failed to start session at {self.config.HOST}:{self.config.PORT}. "
                "Is bbcomm / the Terminal running?"
            )
        self._session = session

    def stop(self) -> None:
        """Stop the Bloomberg session if running."""
        if self._session is not None:
            self.logger.info("Stopping Bloomberg session")
            try:
                self._session.stop()
            finally:
                self._session = None
                self._opened_services.clear()

    def __enter__(self) -> "BlapiWrapper":
        self.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.stop()

    def _ensure_service(self, service_name: str) -> "blpapi.Service":
        """Open a service if not already opened, then return it."""
        if self._session is None:
            raise SessionError("Session not started. Call start() or use context manager.")
        if service_name not in self._opened_services:
            if not self._session.openService(service_name):
                raise SessionError(f"Failed to open service: {service_name}")
            self._opened_services.add(service_name)
        return self._session.getService(service_name)

    # ==================== Internal Request Helpers ====================

    def _send_and_collect(self, request: "blpapi.Request") -> List["blpapi.Message"]:
        """
        Send a request and synchronously collect all response messages until
        a final RESPONSE event arrives or REQUEST_TIMEOUT_MS elapses.
        """
        if self._session is None:
            raise SessionError("Session not started.")

        try:
            self._session.sendRequest(request)
        except Exception as e:
            raise RequestError(f"Failed to send request: {e}") from e

        messages: List["blpapi.Message"] = []
        elapsed_ms = 0
        poll_ms = self.config.EVENT_TIMEOUT_MS
        timeout_ms = self.config.REQUEST_TIMEOUT_MS

        while True:
            event = self._session.nextEvent(poll_ms)
            etype = event.eventType()

            if etype in (blpapi.Event.PARTIAL_RESPONSE, blpapi.Event.RESPONSE):
                for msg in event:
                    messages.append(msg)
                if etype == blpapi.Event.RESPONSE:
                    return messages
            elif etype == blpapi.Event.TIMEOUT:
                elapsed_ms += poll_ms
                if elapsed_ms >= timeout_ms:
                    raise RequestError(
                        f"Request timed out after {timeout_ms}ms"
                    )
            elif etype in (
                blpapi.Event.SESSION_STATUS,
                blpapi.Event.SERVICE_STATUS,
                blpapi.Event.ADMIN,
            ):
                # Status events — log at debug; keep waiting
                for msg in event:
                    self.logger.debug(f"Status: {msg}")
            else:
                # Unhandled event type — log and continue
                for msg in event:
                    self.logger.debug(f"Event {etype}: {msg}")

    @staticmethod
    def _check_response_error(msg: "blpapi.Message") -> None:
        """Raise ResponseError if a top-level responseError is set on the message."""
        if msg.hasElement("responseError"):
            err = msg.getElement("responseError")
            raise ResponseError(str(err))

    # ==================== Reference Data ====================

    def get_reference_data(
        self,
        securities: Union[str, List[str]],
        fields: Union[str, List[str]],
        overrides: Optional[Dict[str, Any]] = None,
    ) -> pd.DataFrame:
        """
        ReferenceDataRequest — point-in-time field values for one or more securities.

        Args:
            securities: BBG identifier(s), e.g. 'AAPL US Equity'.
            fields: BBG field mnemonic(s), e.g. ['PX_LAST', 'NAME'].
            overrides: Optional dict of fieldId -> value overrides.

        Returns:
            DataFrame indexed by security with one column per requested field.
            Cells where Bloomberg reported a fieldException are left as NaN.
        """
        secs = ensure_list(securities)
        flds = ensure_list(fields)
        if not secs or not all(validate_security(s) for s in secs):
            raise ValidationError(f"Invalid securities: {securities!r}")
        if not flds:
            raise ValidationError("At least one field is required")

        service = self._ensure_service(self.config.REFDATA_SERVICE)
        request = service.createRequest("ReferenceDataRequest")
        for s in secs:
            request.append("securities", s)
        for f in flds:
            request.append("fields", f)
        if overrides:
            ov_elem = request.getElement("overrides")
            for k, v in overrides.items():
                row = ov_elem.appendElement()
                row.setElement("fieldId", k)
                row.setElement("value", v)

        self.logger.info(
            f"ReferenceDataRequest: {len(secs)} securities x {len(flds)} fields"
        )
        messages = self._send_and_collect(request)

        rows: Dict[str, Dict[str, Any]] = {}
        for msg in messages:
            self._check_response_error(msg)
            if not msg.hasElement("securityData"):
                continue
            sec_data_arr = msg.getElement("securityData")
            for i in range(sec_data_arr.numValues()):
                sd = sec_data_arr.getValueAsElement(i)
                ticker = sd.getElementAsString("security")
                row = rows.setdefault(ticker, {})
                if sd.hasElement("securityError"):
                    row["__securityError__"] = str(sd.getElement("securityError"))
                    continue
                fdata = sd.getElement("fieldData")
                for f in flds:
                    if fdata.hasElement(f):
                        try:
                            row[f] = fdata.getElement(f).getValue()
                        except Exception:
                            row[f] = str(fdata.getElement(f))

        df = pd.DataFrame.from_dict(rows, orient="index")
        df.index.name = "security"
        # Preserve requested field order where present
        ordered_cols = [c for c in flds if c in df.columns]
        extra_cols = [c for c in df.columns if c not in ordered_cols]
        return df[ordered_cols + extra_cols]

    # ==================== Historical Data ====================

    def get_historical_data(
        self,
        securities: Union[str, List[str]],
        fields: Union[str, List[str]],
        start_date: DateLike,
        end_date: DateLike,
        periodicity: str = "DAILY",
        overrides: Optional[Dict[str, Any]] = None,
    ) -> pd.DataFrame:
        """
        HistoricalDataRequest — periodic time series.

        Args:
            securities: BBG identifier(s).
            fields: Field mnemonic(s) (e.g. ['PX_LAST', 'PX_VOLUME']).
            start_date / end_date: Accepts datetime, date, or string.
            periodicity: 'DAILY', 'WEEKLY', 'MONTHLY', 'QUARTERLY', 'YEARLY'.
            overrides: Optional fieldId -> value overrides.

        Returns:
            Long-form DataFrame with columns ['security', 'date', <fields...>],
            sorted by (security, date).
        """
        secs = ensure_list(securities)
        flds = ensure_list(fields)
        if not secs or not all(validate_security(s) for s in secs):
            raise ValidationError(f"Invalid securities: {securities!r}")
        if not flds:
            raise ValidationError("At least one field is required")

        valid_periods = {"DAILY", "WEEKLY", "MONTHLY", "QUARTERLY", "YEARLY"}
        if periodicity.upper() not in valid_periods:
            raise ValidationError(
                f"Invalid periodicity '{periodicity}'. Must be one of {sorted(valid_periods)}"
            )

        sd, ed = to_bbg_date(start_date), to_bbg_date(end_date)
        service = self._ensure_service(self.config.REFDATA_SERVICE)
        request = service.createRequest("HistoricalDataRequest")
        for s in secs:
            request.append("securities", s)
        for f in flds:
            request.append("fields", f)
        request.set("startDate", sd)
        request.set("endDate", ed)
        request.set("periodicitySelection", periodicity.upper())
        if overrides:
            ov_elem = request.getElement("overrides")
            for k, v in overrides.items():
                row = ov_elem.appendElement()
                row.setElement("fieldId", k)
                row.setElement("value", v)

        self.logger.info(
            f"HistoricalDataRequest: {len(secs)} secs x {len(flds)} fields "
            f"{sd}..{ed} {periodicity}"
        )
        messages = self._send_and_collect(request)

        records: List[Dict[str, Any]] = []
        for msg in messages:
            self._check_response_error(msg)
            if not msg.hasElement("securityData"):
                continue
            sd_elem = msg.getElement("securityData")
            ticker = sd_elem.getElementAsString("security")
            if sd_elem.hasElement("securityError"):
                self.logger.warning(
                    f"securityError for {ticker}: {sd_elem.getElement('securityError')}"
                )
                continue
            fda = sd_elem.getElement("fieldData")
            for i in range(fda.numValues()):
                pt = fda.getValueAsElement(i)
                rec: Dict[str, Any] = {"security": ticker}
                if pt.hasElement("date"):
                    rec["date"] = pt.getElementAsDatetime("date")
                for f in flds:
                    if pt.hasElement(f):
                        try:
                            rec[f] = pt.getElement(f).getValue()
                        except Exception:
                            rec[f] = None
                records.append(rec)

        df = pd.DataFrame.from_records(records)
        if not df.empty:
            df = df.sort_values(["security", "date"]).reset_index(drop=True)
        return df

    # ==================== Intraday Bars ====================

    def get_intraday_bars(
        self,
        security: str,
        start_dt: Union[str, datetime],
        end_dt: Union[str, datetime],
        event_type: str = "TRADE",
        interval: int = 1,
    ) -> pd.DataFrame:
        """
        IntradayBarRequest — OHLCV bars for a single security.

        Args:
            security: Single BBG identifier.
            start_dt / end_dt: datetime or ISO-ish string. Naive values are
                interpreted as UTC by blpapi.
            event_type: 'TRADE', 'BID', 'ASK', 'BID_BEST', 'ASK_BEST', etc.
            interval: Bar size in minutes (1..1440).

        Returns:
            DataFrame with columns [time, open, high, low, close, volume,
            numEvents, value].
        """
        if not validate_security(security):
            raise ValidationError(f"Invalid security: {security!r}")
        if not (1 <= interval <= 1440):
            raise ValidationError("interval must be between 1 and 1440 minutes")

        s_dt = to_bbg_datetime(start_dt)
        e_dt = to_bbg_datetime(end_dt)

        service = self._ensure_service(self.config.REFDATA_SERVICE)
        request = service.createRequest("IntradayBarRequest")
        request.set("security", security)
        request.set("eventType", event_type)
        request.set("interval", interval)
        request.set("startDateTime", s_dt)
        request.set("endDateTime", e_dt)

        self.logger.info(
            f"IntradayBarRequest: {security} {event_type} {interval}min "
            f"{s_dt}..{e_dt}"
        )
        messages = self._send_and_collect(request)

        records: List[Dict[str, Any]] = []
        for msg in messages:
            self._check_response_error(msg)
            if not msg.hasElement("barData"):
                continue
            bd = msg.getElement("barData")
            if not bd.hasElement("barTickData"):
                continue
            arr = bd.getElement("barTickData")
            for i in range(arr.numValues()):
                bar = arr.getValueAsElement(i)
                records.append({
                    "time": bar.getElementAsDatetime("time"),
                    "open": bar.getElementAsFloat("open"),
                    "high": bar.getElementAsFloat("high"),
                    "low": bar.getElementAsFloat("low"),
                    "close": bar.getElementAsFloat("close"),
                    "volume": bar.getElementAsInteger("volume"),
                    "numEvents": bar.getElementAsInteger("numEvents"),
                    "value": bar.getElementAsFloat("value"),
                })

        df = pd.DataFrame.from_records(records)
        if not df.empty:
            df = df.sort_values("time").reset_index(drop=True)
        return df

    # ==================== Intraday Ticks ====================

    def get_intraday_ticks(
        self,
        security: str,
        start_dt: Union[str, datetime],
        end_dt: Union[str, datetime],
        event_types: Union[str, List[str]] = "TRADE",
        include_condition_codes: bool = False,
    ) -> pd.DataFrame:
        """
        IntradayTickRequest — tick-by-tick data for a single security.

        Args:
            security: Single BBG identifier.
            start_dt / end_dt: datetime or string (UTC).
            event_types: One or more of 'TRADE', 'BID', 'ASK', 'BID_BEST',
                'ASK_BEST', etc.
            include_condition_codes: If True, request conditionCodes field.

        Returns:
            DataFrame with columns [time, type, value, size, conditionCodes?].
        """
        if not validate_security(security):
            raise ValidationError(f"Invalid security: {security!r}")
        ev_types = ensure_list(event_types)

        s_dt = to_bbg_datetime(start_dt)
        e_dt = to_bbg_datetime(end_dt)

        service = self._ensure_service(self.config.REFDATA_SERVICE)
        request = service.createRequest("IntradayTickRequest")
        request.set("security", security)
        for et in ev_types:
            request.append("eventTypes", et)
        request.set("startDateTime", s_dt)
        request.set("endDateTime", e_dt)
        if include_condition_codes:
            request.set("includeConditionCodes", True)

        self.logger.info(
            f"IntradayTickRequest: {security} {ev_types} {s_dt}..{e_dt}"
        )
        messages = self._send_and_collect(request)

        records: List[Dict[str, Any]] = []
        for msg in messages:
            self._check_response_error(msg)
            if not msg.hasElement("tickData"):
                continue
            td_outer = msg.getElement("tickData")
            if not td_outer.hasElement("tickData"):
                continue
            arr = td_outer.getElement("tickData")
            for i in range(arr.numValues()):
                t = arr.getValueAsElement(i)
                rec: Dict[str, Any] = {
                    "time": t.getElementAsDatetime("time"),
                    "type": t.getElementAsString("type"),
                    "value": t.getElementAsFloat("value"),
                    "size": t.getElementAsInteger("size") if t.hasElement("size") else None,
                }
                if include_condition_codes and t.hasElement("conditionCodes"):
                    rec["conditionCodes"] = t.getElementAsString("conditionCodes")
                records.append(rec)

        df = pd.DataFrame.from_records(records)
        if not df.empty:
            df = df.sort_values("time").reset_index(drop=True)
        return df

    # ==================== Utilities ====================

    def retry_fetch(self, func, *args, max_retries: Optional[int] = None, **kwargs) -> Any:
        """Call `func` with retry/backoff using config defaults."""
        max_retries = max_retries or self.config.MAX_RETRIES
        delay = self.config.RETRY_DELAY
        last_exc: Optional[Exception] = None
        for attempt in range(max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_exc = e
                if attempt < max_retries - 1:
                    self.logger.warning(
                        f"Attempt {attempt + 1} failed: {e}. Retrying in {delay}s..."
                    )
                    sleep(delay)
                    delay *= 2
        raise last_exc  # type: ignore[misc]

    def __repr__(self) -> str:
        state = "running" if self._session is not None else "stopped"
        return f"BlapiWrapper({self.config.HOST}:{self.config.PORT}, {state})"
