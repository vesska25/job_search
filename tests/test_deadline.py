import time

import pytest

from src.utils.deadline import SourceDeadlineExceeded, source_deadline


def test_deadline_interrupts_a_blocked_source():
    started = time.monotonic()
    with pytest.raises(SourceDeadlineExceeded):
        with source_deadline(0.3):
            while True:
                time.sleep(0.05)
    assert time.monotonic() - started < 3


def test_deadline_is_not_swallowed_by_broad_except():
    caught_by_exception = False
    try:
        with source_deadline(0.2):
            try:
                time.sleep(2)
            except Exception:  # noqa: BLE001 - what an adapter or the HTTP stack might do
                caught_by_exception = True
    except SourceDeadlineExceeded:
        pass
    assert not caught_by_exception


def test_no_limit_means_no_interruption():
    with source_deadline(None):
        time.sleep(0.05)
    with source_deadline(0):
        time.sleep(0.05)


def test_timer_is_cleared_after_a_fast_source():
    with source_deadline(0.2):
        pass
    time.sleep(0.4)   # would raise in the main thread if the alarm were still armed
