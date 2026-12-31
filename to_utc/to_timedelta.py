from __future__ import annotations  # delay type hint evaluation

import re
import numbers
from datetime import timedelta
from typing import Union

# Optional libs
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
    import pendulum

    HAS_PENDULUM = True
except ImportError:
    HAS_PENDULUM = False


TimedeltaLike = Union[
    int,
    float,
    str,
    timedelta,
    "pd.Timedelta",  # if pandas available
    "np.timedelta64",  # if numpy available
    "pendulum.Duration",  # if pendulum available
]


def to_timedelta(
    value: TimedeltaLike,
) -> timedelta:
    """Convert many timedelta-like values to datetime.timedelta."""

    # - Pandas: NaT and Timedelta, a timedelta subclass

    if HAS_PANDAS and value is pd.NaT:
        raise ValueError("pandas.NaT is not a valid timedelta")
    if HAS_PANDAS and isinstance(value, pd.Timedelta):
        return value.to_pytimedelta()

    # - Datetime.timedelta, a plain one — never a subclass (pendulum.Duration)

    if isinstance(value, timedelta) and not (
        HAS_PENDULUM and isinstance(value, pendulum.Duration)
    ):
        return timedelta(
            days=value.days, seconds=value.seconds, microseconds=value.microseconds
        )

    # - Numbers -> seconds (but make sure we don't catch timedelta objects)

    if isinstance(value, numbers.Real) and (
        not HAS_NUMPY or not isinstance(value, np.timedelta64)
    ):
        return timedelta(
            seconds=float(value),
        )

    # - Strings

    if isinstance(value, str):
        # Try compact units then word units
        try:
            _UNIT_SECONDS = {
                "d": 86400,
                "h": 3600,
                "m": 60,
                "s": 1,
            }

            s = value.replace(" ", "").lower()

            # Try frequency (d/h/m/s) or pandas-like order-free combos
            m = re.fullmatch(
                r"(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?",
                s,
            )
            if m and any(m.groups()):
                d, h, mi, se = (int(x) if x else 0 for x in m.groups())
                return timedelta(
                    days=d,
                    hours=h,
                    minutes=mi,
                    seconds=se,
                )

            # Accept order-free sequences like "2h30m15s" already covered above
            # Also accept single unit like "90s" or "48h" via a simple scan
            m = re.fullmatch(r"(\d+)([dhms])", s)
            if m:
                n = int(m.group(1))
                u = m.group(2)
                return timedelta(
                    seconds=n * _UNIT_SECONDS[u],
                )

            raise ValueError(f"Unknown timedelta string format: {value}")

        except ValueError:
            # Fallback: words

            _WORD_UNITS = {
                "days": 86400,
                "day": 86400,
                "hours": 3600,
                "hour": 3600,
                "mins": 60,
                "minutes": 60,
                "minute": 60,
                "min": 60,
                "seconds": 1,
                "second": 1,
                "sec": 1,
                "s": 1,
            }

            # e.g., "2 hours 30 minutes", "1 day", "5min 10sec"
            # Match at the cursor so a sign or decimal point cannot be skipped.
            text = value.strip().lower()
            token = re.compile(r"(\d+)\s*([a-z]+)\s*")
            pos = 0
            total = 0
            while match := token.match(text, pos):
                num, unit = match.groups()
                if unit not in _WORD_UNITS:
                    raise ValueError(f"Unknown time unit '{unit}' in string: {value}")
                total += int(num) * _WORD_UNITS[unit]
                pos = match.end()
            if pos == 0 or pos != len(text):
                raise ValueError(f"Invalid timedelta string format: {value}")
            return timedelta(
                seconds=total,
            )

    # - Numpy timedelta64

    if HAS_NUMPY and isinstance(value, np.timedelta64):
        if str(value) == "NaT":
            raise ValueError("numpy.timedelta64('NaT') is not a valid timedelta")

        # Prefer pandas if present for edge units
        if HAS_PANDAS:
            # pd.to_timedelta returns Timedelta; .to_pytimedelta -> datetime.timedelta
            return pd.to_timedelta(value).to_pytimedelta()  # type: ignore[arg-type]

        # Fallback: normalize to nanoseconds then build timedelta
        # Works for time-based units. Month/Year are not supported
        # Convert to ns
        try:
            ns = value.astype("timedelta64[ns]").astype("int64")
        except (ValueError, TypeError):
            raise ValueError("Unsupported numpy timedelta64 unit (likely months/years)")

        # Convert ns -> seconds + microseconds precisely
        seconds, nanos_rem = divmod(int(ns), 1_000_000_000)
        microseconds = nanos_rem // 1_000
        return timedelta(
            seconds=seconds,
            microseconds=microseconds,
        )

    # - Numpy numeric scalars

    if HAS_NUMPY and isinstance(value, (np.integer, np.floating)):
        return timedelta(
            seconds=float(value),
        )

    # - Pendulum Duration

    if HAS_PENDULUM and isinstance(value, pendulum.Duration):
        return timedelta(
            seconds=float(value.total_seconds()),
        )

    raise TypeError(f"Cannot convert type {type(value).__name__} to timedelta")
