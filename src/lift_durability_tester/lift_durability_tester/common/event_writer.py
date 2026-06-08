"""JSON Lines event writer."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class EventWriter:
    def __init__(self, path: Path, clock: callable | None = None) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._clock = clock or time.monotonic
        self._start_time = self._clock()
        self._file = self.path.open("a", encoding="utf-8")

    def write(self, event: str, **fields: Any) -> None:
        row = {"time_sec": round(self._clock() - self._start_time, 6), "event": event}
        row.update(fields)
        self._file.write(json.dumps(row, sort_keys=True) + "\n")
        self._file.flush()

    def close(self) -> None:
        self._file.close()

    def __enter__(self) -> "EventWriter":
        return self

    def __exit__(self, _exc_type, _exc, _tb) -> None:
        self.close()
