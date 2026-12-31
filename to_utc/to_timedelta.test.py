from datetime import timedelta

import numpy as np
import pandas as pd
import pendulum
import pytest
from inline_snapshot import snapshot

from to_utc.to_timedelta import to_timedelta


def test_strings():
    assert to_timedelta("2m") == snapshot(timedelta(seconds=120))
    assert to_timedelta("1h30m15s") == snapshot(timedelta(seconds=5415))
    assert to_timedelta("2 hours 5 minutes") == snapshot(timedelta(seconds=7500))
    assert to_timedelta(" 1 HOUR\t30 minutes ") == snapshot(timedelta(seconds=5400))
    assert to_timedelta("5min10sec") == snapshot(timedelta(seconds=310))
    assert to_timedelta("0 seconds") == snapshot(timedelta(0))


@pytest.mark.parametrize(
    "value",
    [
        "1.5 hours",
        "-2 hours",
        "-1s",
        "about 2 hours",
        "1 hour -30 minutes",
        "1 hour 30",
        "2 hours later",
    ],
)
def test_word_units_must_cover_the_whole_string(value):
    with pytest.raises(ValueError, match="Invalid timedelta string format"):
        to_timedelta(value)


def test_empty_string():
    with pytest.raises(ValueError) as error:
        to_timedelta("")
    assert str(error.value) == snapshot("Invalid timedelta string format: ")


def test_numbers():
    assert to_timedelta(2.5) == snapshot(timedelta(seconds=2, microseconds=500000))


def test_libraries():
    assert to_timedelta(np.timedelta64(90, "s")) == snapshot(timedelta(seconds=90))
    assert to_timedelta(np.timedelta64(2, "h")) == snapshot(timedelta(seconds=7200))
    assert to_timedelta(pd.Timedelta("1D")) == snapshot(timedelta(days=1))
    assert to_timedelta(
        pendulum.duration(days=1, hours=2, minutes=3, seconds=4)
    ) == snapshot(timedelta(days=1, seconds=7384))
