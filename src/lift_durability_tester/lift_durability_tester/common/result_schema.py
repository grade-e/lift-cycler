"""Result schema helpers."""

from dataclasses import asdict, dataclass, field
from typing import Any


SCHEMA_VERSION = "1.0"
TOOL_NAME = "lift-durability-tester"
TASK_TYPE = "lift_cycle_durability"


@dataclass
class ResultSummary:
    up_success_count: int = 0
    down_success_count: int = 0
    failure_count: int = 0
    avg_up_duration_sec: float | None = None
    avg_down_duration_sec: float | None = None
    max_up_duration_sec: float | None = None
    max_down_duration_sec: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class TestResult:
    status: str
    repeat_count: int
    completed_cycles: int
    completed_commands: int
    failed_cycle_index: int | None = None
    failed_command: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    summary: ResultSummary = field(default_factory=ResultSummary)
    final_state_return: dict[str, Any] | None = None
    artifacts: dict[str, str] = field(
        default_factory=lambda: {
            "events": "events.jsonl",
            "cycles": "cycles.csv",
            "summary": "summary.txt",
        }
    )

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data.update(
            {
                "schema_version": SCHEMA_VERSION,
                "tool": TOOL_NAME,
                "task_type": TASK_TYPE,
            }
        )
        return data
