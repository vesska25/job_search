"""Wall-clock limit for one source.

`requests` applies its timeout to every single socket read, not to the whole request, so a server that trickles
bytes (or never closes the response) can block a run for ever. This guard raises after `seconds` no matter what the
code underneath is doing. It derives from BaseException so that no broad `except Exception` inside an adapter or
the HTTP stack can swallow it or retry it; the caller in `main.run` catches it explicitly.

Works only in the main thread of a POSIX process (SIGALRM); elsewhere it is a no-op.
"""
from __future__ import annotations

import signal
import threading
from contextlib import contextmanager


class SourceDeadlineExceeded(BaseException):
    pass


@contextmanager
def source_deadline(seconds: float | None):
    usable = (bool(seconds) and seconds > 0 and hasattr(signal, "SIGALRM")
              and threading.current_thread() is threading.main_thread())
    if not usable:
        yield
        return

    def _raise(signum, frame):  # noqa: ARG001
        raise SourceDeadlineExceeded(f"source exceeded the {seconds:g} s time limit")

    previous = signal.signal(signal.SIGALRM, _raise)
    signal.setitimer(signal.ITIMER_REAL, float(seconds))
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
