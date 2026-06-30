"""Lightweight, dependency-free monitoring.

Two things you always want around an LLM workflow:

- **structured (JSON) logs** you can ship to any log backend, and
- **counters / timings** for dashboards and alerts.

This is a minimal in-process implementation. In production the same call sites
would emit to OpenTelemetry / Azure Monitor, but the instrumentation points are
identical: one ``span`` per node, one counter per decision.
"""

from __future__ import annotations

import json
import logging
import time
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass, field


class _JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {"level": record.levelname, "event": record.getMessage()}
        if isinstance(record.args, dict):
            payload.update(record.args)
        return json.dumps(payload)


def get_logger(name: str = "workflow") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(_JsonFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


@dataclass
class Telemetry:
    """Counters + timings for one run (or aggregate across runs)."""

    logger: logging.Logger = field(default_factory=get_logger)
    counters: Counter = field(default_factory=Counter)
    timings_ms: dict[str, float] = field(default_factory=dict)

    def incr(self, name: str, by: int = 1) -> None:
        self.counters[name] += by

    def log(self, event: str, **fields) -> None:
        self.logger.info(event, fields)

    @contextmanager
    def span(self, name: str):
        """Time a block, record its latency, and log start/end."""
        start = time.perf_counter()
        self.log("span.start", span=name)
        try:
            yield
        finally:
            elapsed = (time.perf_counter() - start) * 1000
            self.timings_ms[name] = round(elapsed, 2)
            self.log("span.end", span=name, ms=self.timings_ms[name])

    def snapshot(self) -> dict:
        return {"counters": dict(self.counters), "timings_ms": self.timings_ms}
