"""
Utility functions for BLPAPI wrapper
"""

from datetime import datetime, date
from typing import Any, List, Union
from loguru import logger


DateLike = Union[str, date, datetime]


def get_logger(name: str = "blapi_wrapper"):
    """Get a configured loguru logger bound with `name`."""
    return logger.bind(name=name)


def to_bbg_date(d: DateLike) -> str:
    """
    Coerce a date/datetime/str into Bloomberg's YYYYMMDD format.

    Accepts datetime, date, or strings in YYYYMMDD or YYYY-MM-DD form.
    """
    if isinstance(d, datetime):
        return d.strftime("%Y%m%d")
    if isinstance(d, date):
        return d.strftime("%Y%m%d")
    if isinstance(d, str):
        s = d.strip()
        for fmt in ("%Y%m%d", "%Y-%m-%d", "%Y/%m/%d"):
            try:
                return datetime.strptime(s, fmt).strftime("%Y%m%d")
            except ValueError:
                continue
        raise ValueError(f"Cannot parse date string: {d!r}")
    raise TypeError(f"Unsupported date type: {type(d).__name__}")


def to_bbg_datetime(dt: Union[str, datetime]) -> datetime:
    """
    Coerce input into a datetime suitable for IntradayBar/Tick requests.

    blpapi accepts naive datetimes interpreted as UTC.
    """
    if isinstance(dt, datetime):
        return dt
    if isinstance(dt, str):
        s = dt.strip()
        for fmt in (
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%d %H:%M:%S",
            "%Y%m%dT%H%M%S",
            "%Y%m%d %H%M%S",
            "%Y-%m-%d",
            "%Y%m%d",
        ):
            try:
                return datetime.strptime(s, fmt)
            except ValueError:
                continue
        raise ValueError(f"Cannot parse datetime string: {dt!r}")
    raise TypeError(f"Unsupported datetime type: {type(dt).__name__}")


def validate_security(sec: str) -> bool:
    """
    Loose validation of a Bloomberg security identifier.

    Real BBG identifiers vary widely (e.g., 'AAPL US Equity', 'CL1 Comdty',
    'USDJPY Curncy', '/cusip/912828YK0', '/isin/US0378331005'). We just
    require a non-empty string with no leading/trailing whitespace surprises.
    """
    return isinstance(sec, str) and bool(sec.strip())


def element_to_python(elem: Any) -> Any:
    """
    Recursively convert a blpapi.Element into native Python objects
    (dict / list / scalar). Useful for debugging or building DataFrames.
    """
    # Imported lazily so utils doesn't hard-depend on blpapi at import time
    import blpapi  # noqa: F401

    if elem.isNull():
        return None

    dtype = elem.datatype()
    # Sequence (struct-like): map of named sub-elements
    if elem.isComplexType() and not elem.isArray():
        return {
            sub.name().__str__(): element_to_python(sub)
            for sub in elem.elements()
        }
    # Array: list of values or sub-structures
    if elem.isArray():
        return [element_to_python(elem.getValueAsElement(i))
                if elem.elementDefinition().typeDefinition().isComplexType()
                else elem.getValue(i)
                for i in range(elem.numValues())]

    # Scalar
    try:
        return elem.getValue()
    except Exception:
        return str(elem)


def ensure_list(x: Union[str, List[str]]) -> List[str]:
    """Wrap a single string into a one-element list; pass lists through."""
    if isinstance(x, str):
        return [x]
    return list(x)
