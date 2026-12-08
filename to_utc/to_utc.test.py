from datetime import date, datetime, timezone

import arrow
import numpy as np
import pandas as pd
import pendulum
import pytest
from inline_snapshot import snapshot

from to_utc.to_naive_utc import to_naive_utc
from to_utc.to_utc import to_utc


def test_strings():
    assert to_utc("2020.01.01") == snapshot(datetime(2020, 1, 1, tzinfo=timezone.utc))
    assert to_utc("2022-09-05T15:00:00") == snapshot(
        datetime(2022, 9, 5, hour=15, tzinfo=timezone.utc)
    )
    assert to_utc("2022-09-05T18:00:00+03:00") == snapshot(
        datetime(2022, 9, 5, hour=15, tzinfo=timezone.utc)
    )
    assert to_utc("2025-08-11T14:23:45Z") == snapshot(
        datetime(2025, 8, 11, hour=14, minute=23, second=45, tzinfo=timezone.utc)
    )


def test_datetimes_and_dates():
    assert to_utc(datetime(2024, 1, 1, 12, tzinfo=timezone.utc)) == snapshot(
        datetime(2024, 1, 1, hour=12, tzinfo=timezone.utc)
    )
    assert to_utc(datetime(2024, 1, 1, 12)) == snapshot(
        datetime(2024, 1, 1, hour=12, tzinfo=timezone.utc)
    )
    assert to_utc(date(2024, 1, 1)) == snapshot(
        datetime(2024, 1, 1, tzinfo=timezone.utc)
    )


def test_epoch_numbers():
    assert to_utc(1_700_000_000) == snapshot(
        datetime(2023, 11, 14, hour=22, minute=13, second=20, tzinfo=timezone.utc)
    )
    assert to_utc(1_700_000_000_000) == snapshot(
        datetime(2023, 11, 14, hour=22, minute=13, second=20, tzinfo=timezone.utc)
    )
    assert to_utc(1_700_000_000_000_000) == snapshot(
        datetime(2023, 11, 14, hour=22, minute=13, second=20, tzinfo=timezone.utc)
    )
    assert to_utc(np.int64(1_700_000_000)) == snapshot(  # type: ignore[arg-type]
        datetime(2023, 11, 14, hour=22, minute=13, second=20, tzinfo=timezone.utc)
    )


def test_libraries():
    assert to_utc(
        pendulum.datetime(2024, 1, 1, 15, tz="Europe/Luxembourg")
    ) == snapshot(datetime(2024, 1, 1, hour=14, tzinfo=timezone.utc))
    assert to_utc(pd.Timestamp(2024, 2, 1, 10, 30, 5)) == snapshot(
        datetime(2024, 2, 1, hour=10, minute=30, second=5, tzinfo=timezone.utc)
    )
    assert to_utc(
        pd.Timestamp("2024-02-01T10:30:05", tz="Europe/Luxembourg")
    ) == snapshot(
        datetime(2024, 2, 1, hour=9, minute=30, second=5, tzinfo=timezone.utc)
    )
    assert to_utc(np.datetime64("2024-03-01T12:00:00")) == snapshot(
        datetime(2024, 3, 1, hour=12, tzinfo=timezone.utc)
    )
    assert to_utc(arrow.get("2024-04-01T10:00:00+02:00")) == snapshot(
        datetime(2024, 4, 1, hour=8, tzinfo=timezone.utc)
    )


def test_not_a_time():
    with pytest.raises(ValueError) as error:
        to_utc(pd.NaT)  # type: ignore[arg-type]
    assert str(error.value) == snapshot("pandas.NaT is not a valid datetime")

    with pytest.raises(ValueError) as error:
        to_utc(np.datetime64("NaT"))
    assert str(error.value) == snapshot(
        "numpy.datetime64('NaT') is not a valid datetime"
    )


def test_naive_utc():
    assert to_naive_utc("2022-09-05T18:00:00+03:00") == snapshot(
        datetime(2022, 9, 5, hour=15)
    )
