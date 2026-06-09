"""Lift cycle durability runner."""

from __future__ import annotations

import statistics
import time
from pathlib import Path
from typing import Callable

from lift_durability_tester.common.result_schema import ResultSummary, TestResult
from lift_durability_tester.common.timing import TimingConfig
from lift_durability_tester.cycle.cycle_result import CommandCycleResult
from lift_durability_tester.cycle.transition_validator import TransitionValidator
from lift_durability_tester.integration.artifact_writer import ArtifactWriter
from lift_durability_tester.interface.lift_command_client import LiftCommandClient
from lift_durability_tester.interface.lift_status_monitor import LiftStatusMonitor
from lift_durability_tester.recording.lift_cycle_recorder import LiftCycleRecorder
from lift_durability_tester.recording.lift_event_recorder import LiftEventRecorder


class LiftCycleRunner:
    def __init__(
        self,
        command_client: LiftCommandClient,
        status_monitor: LiftStatusMonitor,
        validator: TransitionValidator,
        event_recorder: LiftEventRecorder,
        cycle_recorder: LiftCycleRecorder,
        timing: TimingConfig,
        repeat_count: int,
        sequence: list[str],
        stop_on_first_failure: bool = True,
        max_allowed_failures: int = 0,
        final_state: str = "down",
        return_to_final_state_on_success: bool = True,
        return_to_final_state_on_failure: bool = False,
        poll_callback: Callable[[], None] | None = None,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.command_client = command_client
        self.status_monitor = status_monitor
        self.validator = validator
        self.event_recorder = event_recorder
        self.cycle_recorder = cycle_recorder
        self.timing = timing
        self.repeat_count = repeat_count
        self.sequence = sequence
        self.stop_on_first_failure = stop_on_first_failure
        self.max_allowed_failures = max_allowed_failures
        self.final_state = final_state
        self.return_to_final_state_on_success = return_to_final_state_on_success
        self.return_to_final_state_on_failure = return_to_final_state_on_failure
        self.poll_callback = poll_callback or (lambda: None)
        self.clock = clock or time.monotonic
        self.command_results: list[CommandCycleResult] = []
        self.completed_cycles = 0
        self.completed_commands = 0
        self.final_state_return_result: CommandCycleResult | None = None
        self._last_recorded_status: str | None = None

    def run(self, output_dir: Path) -> TestResult:
        try:
            self.event_recorder.record(
                "test_started",
                repeat_count=self.repeat_count,
                sequence=self.sequence,
            )

            failure: CommandCycleResult | None = None
            for cycle_index in range(1, self.repeat_count + 1):
                cycle_failed = False
                for command in self.sequence:
                    result = self.run_command(cycle_index, command)
                    self.command_results.append(result)
                    self.cycle_recorder.write_result(result)
                    if result.success:
                        self.completed_commands += 1
                        continue

                    failure = result
                    cycle_failed = True
                    if (
                        self.stop_on_first_failure
                        or self._failure_count() > self.max_allowed_failures
                    ):
                        break
                if cycle_failed:
                    if (
                        self.stop_on_first_failure
                        or self._failure_count() > self.max_allowed_failures
                    ):
                        break
                else:
                    self.completed_cycles = cycle_index

            status = "success" if failure is None else "failed"
            should_return = (
                status == "success" and self.return_to_final_state_on_success
            ) or (status != "success" and self.return_to_final_state_on_failure)
            final_failure = self._try_return_to_final_state(should_return)
            if final_failure is not None:
                failure = final_failure
                status = "failed"

            result = TestResult(
                status=status,
                repeat_count=self.repeat_count,
                completed_cycles=self.completed_cycles,
                completed_commands=self.completed_commands,
                failed_cycle_index=failure.cycle_index if failure else None,
                failed_command=failure.command if failure else None,
                error_code=failure.error_code if failure else None,
                error_message=failure.error_message if failure else None,
                summary=self._build_summary(),
                final_state_return=(
                    self.final_state_return_result.csv_row()
                    if self.final_state_return_result
                    else None
                ),
            )
            ArtifactWriter(output_dir).write_result_json(result)
            ArtifactWriter(output_dir).write_summary_txt(result)
            self.event_recorder.record("test_finished", **result.to_dict())
            return result
        finally:
            self.event_recorder.close()
            self.cycle_recorder.close()

    def run_command(
        self,
        cycle_index: int,
        command: str,
        phase: str = "test",
    ) -> CommandCycleResult:
        started_at = self.clock()
        start_state = self._wait_for_status()
        target_state = self.validator.target_for(command)
        if start_state is None:
            return self._failure(
                cycle_index,
                command,
                phase,
                "unknown",
                target_state,
                "unknown",
                started_at,
                ["unknown"],
                "status_timeout",
                f"No lift status received within {self.timing.status_timeout_sec} sec.",
            )

        valid, error_code, error_message = self.validator.validate_initial(command, start_state)
        if not valid:
            return self._failure(
                cycle_index,
                command,
                phase,
                start_state,
                target_state,
                start_state,
                started_at,
                [start_state],
                error_code or "invalid_initial_state",
                error_message or "Invalid initial state.",
            )

        self.event_recorder.record(
            "command_sent",
            command=command,
            cycle_index=cycle_index,
            phase=phase,
        )
        if not self.command_client.send_command(command):
            return self._failure(
                cycle_index,
                command,
                phase,
                start_state,
                target_state,
                start_state,
                started_at,
                [start_state],
                "command_send_failed",
                f"Failed to send command {command}.",
            )

        path = [start_state]
        first_transition_deadline = started_at + self.timing.first_transition_timeout_sec
        target_deadline = started_at + self.timing.target_reach_timeout_sec
        first_transition_seen = start_state == target_state

        while self.clock() <= target_deadline:
            current = self._poll_status_once()
            if current is None:
                self._sleep_poll()
                continue
            if current != path[-1]:
                previous = path[-1]
                path.append(current)
                self.event_recorder.record(
                    "transition",
                    cycle_index=cycle_index,
                    command=command,
                    phase=phase,
                    **{"from": previous, "to": current},
                )
                first_transition_seen = True
                valid_path, path_error_code, path_error_message = (
                    self.validator.validate_observed_path(command, path)
                )
                if not valid_path:
                    return self._failure(
                        cycle_index,
                        command,
                        phase,
                        start_state,
                        target_state,
                        current,
                        started_at,
                        path,
                        path_error_code or "unexpected_transition",
                        path_error_message or "Unexpected transition.",
                    )

            if not first_transition_seen and self.clock() > first_transition_deadline:
                return self._failure(
                    cycle_index,
                    command,
                    phase,
                    start_state,
                    target_state,
                    path[-1],
                    started_at,
                    path,
                    "no_transition",
                    f"State did not change within {self.timing.first_transition_timeout_sec} sec.",
                )

            if path[-1] == target_state:
                stable_error = self._wait_target_stable(
                    cycle_index,
                    command,
                    phase,
                    target_state,
                    path,
                )
                if stable_error is not None:
                    return self._failure(
                        cycle_index,
                        command,
                        phase,
                        start_state,
                        target_state,
                        stable_error,
                        started_at,
                        path,
                        "unstable_target",
                        "Target %s was not stable for %.3f sec."
                        % (target_state, self.timing.status_stable_time_sec),
                    )
                if self.timing.settle_time_sec > 0:
                    self._sleep_for(self.timing.settle_time_sec)
                result = CommandCycleResult(
                    cycle_index=cycle_index,
                    command=command,
                    start_state=start_state,
                    target_state=target_state,
                    final_state=target_state,
                    result="success",
                    duration_sec=self.clock() - started_at,
                    transition_path=path,
                    phase=phase,
                )
                self.event_recorder.record(
                    "command_result",
                    command=command,
                    cycle_index=cycle_index,
                    phase=phase,
                    result="success",
                    duration_sec=round(result.duration_sec, 6),
                )
                return result

            self._sleep_poll()

        return self._failure(
            cycle_index,
            command,
            phase,
            start_state,
            target_state,
            path[-1],
            started_at,
            path,
            "target_timeout",
            "Target %s not reached within %.3f sec."
            % (target_state, self.timing.target_reach_timeout_sec),
        )

    def _try_return_to_final_state(self, enabled: bool) -> CommandCycleResult | None:
        if not enabled:
            return None
        current = self._wait_for_status()
        if current == self.final_state:
            return None
        if current is None:
            result = CommandCycleResult(
                cycle_index=self.completed_cycles + 1,
                command=self.final_state,
                start_state="unknown",
                target_state=self.final_state,
                final_state="unknown",
                result="failed",
                duration_sec=0.0,
                transition_path=["unknown"],
                phase="final_return",
                error_code="final_state_unknown",
                error_message=(
                    "Cannot confirm final_state because no lift status was received."
                ),
            )
            self._record_final_return_result(result)
            self.event_recorder.record(
                "error",
                phase="final_return",
                error_code=result.error_code,
                error_message=result.error_message,
            )
            return result
        try:
            self.validator.model_for(self.final_state)
        except ValueError:
            self.event_recorder.record(
                "warning",
                error_code="final_state_mismatch",
                message=f"No command model exists for final_state {self.final_state}.",
            )
            result = CommandCycleResult(
                cycle_index=self.completed_cycles + 1,
                command=self.final_state,
                start_state=current,
                target_state=self.final_state,
                final_state=current,
                result="failed",
                duration_sec=0.0,
                transition_path=[current],
                phase="final_return",
                error_code="final_state_mismatch",
                error_message=f"Cannot return to final_state {self.final_state}.",
            )
            self._record_final_return_result(result)
            return result
        result = self.run_command(
            self.completed_cycles + 1,
            self.final_state,
            phase="final_return",
        )
        self._record_final_return_result(result)
        if result.success:
            return None
        return result

    def _record_final_return_result(self, result: CommandCycleResult) -> None:
        self.final_state_return_result = result
        self.command_results.append(result)
        self.cycle_recorder.write_result(result)

    def _wait_target_stable(
        self,
        cycle_index: int,
        command: str,
        phase: str,
        target_state: str,
        path: list[str],
    ) -> str | None:
        deadline = self.clock() + self.timing.status_stable_time_sec
        while self.clock() < deadline:
            current = self._poll_status_once()
            if current is not None and current != target_state:
                previous = path[-1]
                path.append(current)
                self.event_recorder.record(
                    "transition",
                    cycle_index=cycle_index,
                    command=command,
                    phase=phase,
                    **{"from": previous, "to": current},
                )
                return current
            self._sleep_poll()
        return None

    def _wait_for_status(self) -> str | None:
        deadline = self.clock() + self.timing.status_timeout_sec
        while self.clock() <= deadline:
            current = self._poll_status_once()
            if current is not None:
                return current
            self._sleep_poll()
        return None

    def _poll_status_once(self) -> str | None:
        self.poll_callback()
        current = self.status_monitor.get_current_status()
        if current is not None and current != self._last_recorded_status:
            self.event_recorder.record("status_update", status=current)
            self._last_recorded_status = current
        return current

    def _sleep_poll(self) -> None:
        self._sleep_for(self.timing.poll_interval_sec)

    def _sleep_for(self, duration_sec: float) -> None:
        deadline = self.clock() + duration_sec
        while self.clock() < deadline:
            self.poll_callback()
            time.sleep(min(self.timing.poll_interval_sec, max(0.0, deadline - self.clock())))

    def _failure(
        self,
        cycle_index: int,
        command: str,
        phase: str,
        start_state: str,
        target_state: str,
        final_state: str,
        started_at: float,
        path: list[str],
        error_code: str,
        error_message: str,
    ) -> CommandCycleResult:
        result = CommandCycleResult(
            cycle_index=cycle_index,
            command=command,
            start_state=start_state,
            target_state=target_state,
            final_state=final_state,
            result="failed",
            duration_sec=self.clock() - started_at,
            transition_path=path,
            phase=phase,
            error_code=error_code,
            error_message=error_message,
        )
        self.event_recorder.record(
            "error",
            cycle_index=cycle_index,
            command=command,
            phase=phase,
            error_code=error_code,
            error_message=error_message,
        )
        self.event_recorder.record(
            "command_result",
            cycle_index=cycle_index,
            command=command,
            phase=phase,
            result="failed",
            duration_sec=round(result.duration_sec, 6),
            error_code=error_code,
        )
        return result

    def _failure_count(self) -> int:
        return sum(
            1
            for result in self.command_results
            if result.phase == "test" and not result.success
        )

    def _build_summary(self) -> ResultSummary:
        test_results = [result for result in self.command_results if result.phase == "test"]
        up_durations = [
            result.duration_sec
            for result in test_results
            if result.success and result.command == "up"
        ]
        down_durations = [
            result.duration_sec
            for result in test_results
            if result.success and result.command == "down"
        ]
        avg_down_duration = (
            round(statistics.mean(down_durations), 6)
            if down_durations
            else None
        )
        return ResultSummary(
            up_success_count=len(up_durations),
            down_success_count=len(down_durations),
            failure_count=self._failure_count(),
            avg_up_duration_sec=round(statistics.mean(up_durations), 6) if up_durations else None,
            avg_down_duration_sec=avg_down_duration,
            max_up_duration_sec=round(max(up_durations), 6) if up_durations else None,
            max_down_duration_sec=round(max(down_durations), 6) if down_durations else None,
        )
