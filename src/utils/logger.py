"""
Structured logging for IPS-ML.

Every pipeline stage logs to stdout *and* to reports/logs/ips_ml.log so that
a training run started in the background leaves a complete audit trail.

Usage
-----
    from src.utils.logger import get_logger
    log = get_logger(__name__)
    log.info("Loaded %d flows", n)
"""

from __future__ import annotations

import logging
import sys
from typing import Final

from src.utils.config import LOGS_DIR

_FMT: Final[str] = "%(asctime)s | %(levelname)-7s | %(name)-28s | %(message)s"
_DATEFMT: Final[str] = "%H:%M:%S"
_configured: bool = False


def _configure_root() -> None:
    global _configured
    if _configured:
        return

    root = logging.getLogger("src")
    root.setLevel(logging.INFO)
    root.handlers.clear()

    stream = logging.StreamHandler(sys.stdout)
    stream.setFormatter(logging.Formatter(_FMT, _DATEFMT))
    root.addHandler(stream)

    fileh = logging.FileHandler(LOGS_DIR / "ips_ml.log", encoding="utf-8")
    fileh.setFormatter(logging.Formatter(_FMT, _DATEFMT))
    root.addHandler(fileh)

    root.propagate = False
    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger.

    Args:
        name: Usually ``__name__`` of the calling module.

    Returns:
        A ``logging.Logger`` writing to stdout and reports/logs/ips_ml.log.
    """
    _configure_root()
    return logging.getLogger(name if name.startswith("src") else f"src.{name}")


class Timer:
    """Context manager that logs the wall-clock duration of a block.

    Example:
        >>> with Timer("training RandomForest", log):
        ...     model.fit(X, y)
    """

    def __init__(self, label: str, log: logging.Logger) -> None:
        self.label = label
        self.log = log
        self.elapsed: float = 0.0

    def __enter__(self) -> "Timer":
        import time
        self._t0 = time.perf_counter()
        self.log.info("▶ %s ...", self.label)
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        import time
        self.elapsed = time.perf_counter() - self._t0
        if exc_type is None:
            self.log.info("✔ %s finished in %.1f s", self.label, self.elapsed)
        else:
            self.log.error("✘ %s FAILED after %.1f s: %s",
                           self.label, self.elapsed, exc)
        return False
