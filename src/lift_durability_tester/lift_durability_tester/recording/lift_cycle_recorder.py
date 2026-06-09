"""CSV recorder for command cycle results."""

from __future__ import annotations

import csv
from pathlib import Path

from lift_durability_tester.cycle.cycle_result import CommandCycleResult


FIELDNAMES = [
    "cycle_index",
    "phase",
    "command",
    "start_state",
    "target_state",
    "final_state",
    "result",
    "duration_sec",
    "transition_path",
    "error_code",
    "error_message",
]


class LiftCycleRecorder:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = self.path.open("w", encoding="utf-8", newline="")
        self._writer = csv.DictWriter(self._file, fieldnames=FIELDNAMES)
        self._writer.writeheader()
        self._file.flush()

    def write_result(self, result: CommandCycleResult) -> None:
        self._writer.writerow(result.csv_row())
        self._file.flush()

    def close(self) -> None:
        self._file.close()

    def __enter__(self) -> "LiftCycleRecorder":
        return self

    def __exit__(self, _exc_type, _exc, _tb) -> None:
        self.close()
