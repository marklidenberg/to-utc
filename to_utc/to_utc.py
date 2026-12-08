from __future__ import annotations  # delay type hint evaluation

from datetime import date, datetime, timezone
from typing import Union
import numbers
from dateutil.parser import parse as parse_date

try:
    import pendulum

    HAS_PENDULUM = True
except ImportError:
    HAS_PENDULUM = False

try:
    import pandas as pd

    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

try:
    import numpy as np

    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

try:
    import arrow

    HAS_ARROW = True
except ImportError:
    HAS_ARROW = False


COMMON_DATETIME_PATTERNS = [
    "%Y-%m-%d",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y-%m-%dT%H:%M:%S.%fZ",
    "%Y%m%d",
    "%Y%m%d%H%M%S",
    "%Y-%m-%d %H:%M:%S%z",
    "%Y-%m-%dT%H:%M:%S%z",
]


DatetimeLike = Union[
    datetime,
    str,
    int,
    float,
    date,
    # Optional libs (kept as Any to avoid hard deps in type hints)
    "pendulum.DateTime",  # if pendulum installed
    "pd.Timestamp",  # if pandas available
    "np.datetime64",  # if numpy available
    "arrow.Arrow",  # if arrow available
]


def _ensure_utc(
    dt: datetime,
) -> datetime:
    """Return a plain UTC-aware datetime, never a subclass (pendulum, pandas)."""
    dt = dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return datetime(
        dt.year,
        dt.month,
        dt.day,
        dt.hour,
        dt.minute,
        dt.second,
        dt.microsecond,
        tzinfo=timezone.utc,
    )


def _from_epoch_like(
    val: int | float,
) -> datetime:
    """Accept seconds, ms, or μs since epoch. Try in that order."""
    for div in (1, 1_000, 1_000_000):
        try:
            return datetime.fromtimestamp(
                float(val) / div,
                tz=timezone.utc,
            )
        except (ValueError, OSError, OverflowError):
            continue
    raise ValueError(
        f"Numeric value {val} is out of valid datetime range "
        f"(tried as seconds, milliseconds, and microseconds)"
    )


def to_utc(
    value: DatetimeLike,
) -> datetime:
    """Converts any datetime-like value to a UTC-aware datetime."""

    # - Pandas: NaT and Timestamp, both datetime subclasses

    if HAS_PANDAS and value is pd.NaT:
        raise ValueError("pandas.NaT is not a valid datetime")
    if HAS_PANDAS and isinstance(value, pd.Timestamp):
        return _ensure_utc(value.to_pydatetime())

    # - Pendulum

    if HAS_PENDULUM and isinstance(value, pendulum.DateTime):
        return _ensure_utc(value.in_timezone("UTC"))

    # - Builtin datetime/date

    if isinstance(value, datetime):
        return _ensure_utc(value)
    if isinstance(value, date):
        return datetime(
            year=value.year,
            month=value.month,
            day=value.day,
            tzinfo=timezone.utc,
        )

    # - Arrow

    if HAS_ARROW and isinstance(value, arrow.Arrow):
        # Arrow's .to("UTC").datetime already returns timezone-aware datetime
        return _ensure_utc(value.to("UTC").datetime)

    # - Numpy.datetime64

    if HAS_NUMPY and isinstance(value, np.datetime64):
        if str(value) == "NaT":
            raise ValueError("numpy.datetime64('NaT') is not a valid datetime")

        # Use pandas for robust conversion if available
        if HAS_PANDAS:
            return pd.to_datetime(  # type: ignore[arg-type]
                value,
                utc=True,
            ).to_pydatetime()

        # Fallback via ISO string
        return to_utc(str(value))

    # - Numpy scalar integers/floats (epoch)

    if HAS_NUMPY and isinstance(value, (np.integer, np.floating)):
        return _from_epoch_like(float(value))

    # - Plain numbers

    if isinstance(value, numbers.Real):
        return _from_epoch_like(float(value))

    # - Strings

    if isinstance(value, str):
        # - Lower

        s = value.strip().lower()

        # - Try common patterns first

        for pattern in COMMON_DATETIME_PATTERNS:
            try:
                return _ensure_utc(datetime.strptime(s, pattern))
            except Exception:
                continue

        # - Fallback: dateutil

        try:
            return _ensure_utc(parse_date(s))
        except (ValueError, TypeError) as e:
            raise ValueError(f"Unable to parse datetime string: {value}") from e

    raise TypeError(f"Cannot convert type {type(value).__name__} to datetime")
