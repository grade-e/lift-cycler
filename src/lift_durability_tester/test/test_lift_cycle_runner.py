import csv
import json

from lift_durability_tester.common.config import DEFAULT_CONFIG, timing_from_config
from lift_durability_tester.cycle.lift_cycle_runner import LiftCycleRunner
from lift_durability_tester.cycle.transition_validator import TransitionValidator
from lift_durability_tester.recording.lift_cycle_recorder import LiftCycleRecorder
from lift_durability_tester.recording.lift_event_recorder import LiftEventRecorder


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now

    def advance(self, duration: float = 0.01) -> None:
        self.now += duration


class FakeLift:
    def __init__(
        self,
        clock: FakeClock,
        include_middle: bool = True,
        timeout_command: str | None = None,
    ) -> None:
        self.clock = clock
        self.current_status = "down"
        self.include_middle = include_middle
        self.timeout_command = timeout_command
        self.events: list[tuple[float, str]] = []

    def send_command(self, command: str) -> bool:
        if command == self.timeout_command:
            if self.include_middle:
                self.events.append((self.clock() + 0.02, "middle"))
            return True
        if self.include_middle and command in {"up", "down"}:
            self.events.append((self.clock() + 0.02, "middle"))
            self.events.append((self.clock() + 0.04, command))
        else:
            self.events.append((self.clock() + 0.02, command))
        return True

    def get_current_status(self) -> str:
        ready = [event for event in self.events if event[0] <= self.clock()]
        self.events = [event for event in self.events if event[0] > self.clock()]
        for _deadline, status in ready:
            self.current_status = status
        return self.current_status


class StatusDropsAfterTestLift(FakeLift):
    def __init__(self, clock: FakeClock) -> None:
        super().__init__(clock, include_middle=False)
        self.drop_after_sec = 0.06

    def get_current_status(self) -> str | None:
        if self.clock() >= self.drop_after_sec:
            return None
        return super().get_current_status()


def make_runner(
    tmp_path,
    fake_lift: FakeLift,
    clock: FakeClock,
    repeat_count: int = 3,
    sequence: list[str] | None = None,
) -> LiftCycleRunner:
    config = DEFAULT_CONFIG.copy()
    config["test"] = dict(DEFAULT_CONFIG["test"])
    config["test"]["timing"] = dict(DEFAULT_CONFIG["test"]["timing"])
    config["test"]["timing"].update(
        {
            "first_transition_timeout_sec": 0.1,
            "target_reach_timeout_sec": 0.2,
            "settle_time_sec": 0.0,
            "status_stable_time_sec": 0.02,
            "status_timeout_sec": 0.05,
            "poll_interval_sec": 0.005,
        }
    )
    return LiftCycleRunner(
        command_client=fake_lift,
        status_monitor=fake_lift,
        validator=TransitionValidator(config["lift"]),
        event_recorder=LiftEventRecorder(tmp_path),
        cycle_recorder=LiftCycleRecorder(tmp_path / "cycles.csv"),
        timing=timing_from_config(config),
        repeat_count=repeat_count,
        sequence=sequence or ["up", "down"],
        poll_callback=clock.advance,
        clock=clock,
    )


def test_runner_writes_success_artifacts_with_middle(tmp_path):
    clock = FakeClock()
    fake_lift = FakeLift(clock, include_middle=True)
    runner = make_runner(tmp_path, fake_lift, clock)

    result = runner.run(tmp_path)

    assert result.status == "success"
    assert result.completed_cycles == 3
    assert result.completed_commands == 6
    result_json = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert result_json["summary"]["up_success_count"] == 3
    assert (tmp_path / "events.jsonl").exists()
    assert (tmp_path / "cycles.csv").exists()
    assert runner.event_recorder.writer._file.closed
    assert runner.cycle_recorder._file.closed


def test_runner_writes_success_artifacts_without_middle(tmp_path):
    clock = FakeClock()
    fake_lift = FakeLift(clock, include_middle=False)
    runner = make_runner(tmp_path, fake_lift, clock)

    result = runner.run(tmp_path)

    assert result.status == "success"
    assert result.completed_commands == 6


def test_runner_records_target_timeout(tmp_path):
    clock = FakeClock()
    fake_lift = FakeLift(clock, include_middle=True, timeout_command="up")
    runner = make_runner(tmp_path, fake_lift, clock, repeat_count=1)

    result = runner.run(tmp_path)

    assert result.status == "failed"
    assert result.error_code == "target_timeout"
    result_json = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert result_json["error_code"] == "target_timeout"


def test_final_return_is_recorded_without_polluting_test_summary(tmp_path):
    clock = FakeClock()
    fake_lift = FakeLift(clock, include_middle=False)
    runner = make_runner(tmp_path, fake_lift, clock, repeat_count=1, sequence=["up"])

    result = runner.run(tmp_path)

    assert result.status == "success"
    assert result.completed_commands == 1
    result_json = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert result_json["summary"]["up_success_count"] == 1
    assert result_json["summary"]["down_success_count"] == 0
    assert result_json["final_state_return"]["phase"] == "final_return"
    assert result_json["final_state_return"]["command"] == "down"
    assert result_json["final_state_return"]["result"] == "success"

    rows = list(csv.DictReader((tmp_path / "cycles.csv").open(encoding="utf-8")))
    assert [row["phase"] for row in rows] == ["test", "final_return"]


def test_final_return_fails_when_status_is_unknown(tmp_path):
    clock = FakeClock()
    fake_lift = StatusDropsAfterTestLift(clock)
    runner = make_runner(tmp_path, fake_lift, clock, repeat_count=1, sequence=["up"])

    result = runner.run(tmp_path)

    assert result.status == "failed"
    assert result.error_code == "final_state_unknown"
    result_json = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert result_json["final_state_return"]["phase"] == "final_return"
    assert result_json["final_state_return"]["error_code"] == "final_state_unknown"


def test_status_update_events_are_recorded_only_when_status_changes(tmp_path):
    clock = FakeClock()
    fake_lift = FakeLift(clock, include_middle=True)
    runner = make_runner(tmp_path, fake_lift, clock, repeat_count=1, sequence=["up"])

    runner.run(tmp_path)

    events = [
        json.loads(line)
        for line in (tmp_path / "events.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    status_updates = [
        event["status"]
        for event in events
        if event["event"] == "status_update"
    ]
    assert status_updates
    assert all(
        previous != current
        for previous, current in zip(status_updates, status_updates[1:])
    )
