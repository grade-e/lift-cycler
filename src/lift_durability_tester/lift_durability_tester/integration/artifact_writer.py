"""Artifact writer for result JSON and text summaries."""

from __future__ import annotations

import json
from pathlib import Path

from lift_durability_tester.common.result_schema import TestResult


class ArtifactWriter:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def write_result_json(self, result: TestResult) -> Path:
        path = self.output_dir / "result.json"
        path.write_text(json.dumps(result.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return path

    def write_summary_txt(self, result: TestResult) -> Path:
        summary = result.summary
        lines = [
            f"status: {result.status}",
            f"repeat_count: {result.repeat_count}",
            f"completed_cycles: {result.completed_cycles}",
            f"completed_commands: {result.completed_commands}",
            f"failure_count: {summary.failure_count}",
        ]
        if result.error_code:
            lines.extend(
                [
                    f"failed_cycle_index: {result.failed_cycle_index}",
                    f"failed_command: {result.failed_command}",
                    f"error_code: {result.error_code}",
                    f"error_message: {result.error_message}",
                ]
            )
        path = self.output_dir / "summary.txt"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path
