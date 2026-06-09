"""Cycle command result models."""

from dataclasses import dataclass


@dataclass
class CommandCycleResult:
    cycle_index: int
    command: str
    start_state: str
    target_state: str
    final_state: str
    result: str
    duration_sec: float
    transition_path: list[str]
    phase: str = "test"
    error_code: str | None = None
    error_message: str | None = None

    @property
    def success(self) -> bool:
        return self.result == "success"

    def csv_row(self) -> dict[str, str | int | float | None]:
        return {
            "cycle_index": self.cycle_index,
            "phase": self.phase,
            "command": self.command,
            "start_state": self.start_state,
            "target_state": self.target_state,
            "final_state": self.final_state,
            "result": self.result,
            "duration_sec": round(self.duration_sec, 6),
            "transition_path": ">".join(self.transition_path),
            "error_code": self.error_code,
            "error_message": self.error_message,
        }
