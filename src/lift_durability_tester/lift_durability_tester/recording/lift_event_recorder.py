"""Convenience wrapper around JSON Lines events."""

from pathlib import Path
from typing import Any

from lift_durability_tester.common.event_writer import EventWriter


class LiftEventRecorder:
    def __init__(self, output_dir: Path) -> None:
        self.writer = EventWriter(output_dir / "events.jsonl")

    def record(self, event: str, **fields: Any) -> None:
        self.writer.write(event, **fields)

    def close(self) -> None:
        self.writer.close()
