"""ROS 2 executable for lift cycle durability testing."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile

import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node

from lift_durability_tester.common.config import load_config, timing_from_config
from lift_durability_tester.common.exit_codes import CONFIG_ERROR, INTERNAL_ERROR, SUCCESS, TEST_FAILED
from lift_durability_tester.cycle.lift_cycle_runner import LiftCycleRunner
from lift_durability_tester.cycle.transition_validator import TransitionValidator
from lift_durability_tester.interface.custom_command_adapter import RosTopicCommandClient, RosTopicStatusMonitor
from lift_durability_tester.recording.lift_cycle_recorder import LiftCycleRecorder
from lift_durability_tester.recording.lift_event_recorder import LiftEventRecorder


class LiftCycleTesterNode(Node):
    def __init__(self) -> None:
        super().__init__("lift_cycle_tester")
        self._runner_executor: SingleThreadedExecutor | None = None
        self.declare_parameter("config_file", "")
        self.declare_parameter("repeat_count", 100)
        self.declare_parameter("sequence", ["up", "down"])
        self.declare_parameter("command_topic", "/lift/command")
        self.declare_parameter("status_topic", "/lift/status")
        self.declare_parameter("output_dir", "")
        self.declare_parameter("command_ack_timeout_sec", 1.0)
        self.declare_parameter("first_transition_timeout_sec", 3.0)
        self.declare_parameter("target_reach_timeout_sec", 10.0)
        self.declare_parameter("settle_time_sec", 0.5)
        self.declare_parameter("status_stable_time_sec", 0.3)
        self.declare_parameter("status_timeout_sec", 1.0)
        self.declare_parameter("stop_on_first_failure", True)
        self.declare_parameter("final_state", "down")
        self.declare_parameter("return_to_final_state_on_success", True)
        self.declare_parameter("return_to_final_state_on_failure", False)

    def build_runner(self, output_dir: Path) -> LiftCycleRunner:
        config_file = self.get_parameter("config_file").value or None
        config = load_config(config_file)

        config["test"]["repeat_count"] = int(self.get_parameter("repeat_count").value)
        config["test"]["sequence"] = list(self.get_parameter("sequence").value)
        config["interface"]["command"]["topic"] = str(self.get_parameter("command_topic").value)
        config["interface"]["status"]["topic"] = str(self.get_parameter("status_topic").value)
        timing_values = config["test"]["timing"]
        for name in [
            "command_ack_timeout_sec",
            "first_transition_timeout_sec",
            "target_reach_timeout_sec",
            "settle_time_sec",
            "status_stable_time_sec",
            "status_timeout_sec",
        ]:
            timing_values[name] = float(self.get_parameter(name).value)
        config["test"]["failure_policy"]["stop_on_first_failure"] = bool(
            self.get_parameter("stop_on_first_failure").value
        )
        config["safety"]["final_state"] = str(self.get_parameter("final_state").value)
        config["safety"]["return_to_final_state_on_success"] = bool(
            self.get_parameter("return_to_final_state_on_success").value
        )
        config["safety"]["return_to_final_state_on_failure"] = bool(
            self.get_parameter("return_to_final_state_on_failure").value
        )

        command_client = RosTopicCommandClient(
            self,
            config["interface"]["command"]["topic"],
            config["interface"]["command"].get("command_field", "command"),
            float(timing_values["command_ack_timeout_sec"]),
        )
        status_monitor = RosTopicStatusMonitor(
            self,
            config["interface"]["status"]["topic"],
            config["interface"]["status"].get("status_field", "state"),
        )
        self._runner_executor = SingleThreadedExecutor()
        self._runner_executor.add_node(self)

        return LiftCycleRunner(
            command_client=command_client,
            status_monitor=status_monitor,
            validator=TransitionValidator(config["lift"]),
            event_recorder=LiftEventRecorder(output_dir),
            cycle_recorder=LiftCycleRecorder(output_dir / "cycles.csv"),
            timing=timing_from_config(config),
            repeat_count=int(config["test"]["repeat_count"]),
            sequence=list(config["test"]["sequence"]),
            stop_on_first_failure=bool(config["test"]["failure_policy"]["stop_on_first_failure"]),
            max_allowed_failures=int(config["test"]["failure_policy"].get("max_allowed_failures", 0)),
            final_state=str(config["safety"]["final_state"]),
            return_to_final_state_on_success=bool(config["safety"]["return_to_final_state_on_success"]),
            return_to_final_state_on_failure=bool(config["safety"]["return_to_final_state_on_failure"]),
            poll_callback=lambda: self._runner_executor.spin_once(timeout_sec=0.01),
        )


def main(args: list[str] | None = None) -> int:
    rclpy.init(args=args)
    node = LiftCycleTesterNode()
    try:
        output_dir_param = node.get_parameter("output_dir").value
        output_dir = Path(output_dir_param) if output_dir_param else Path(tempfile.mkdtemp(prefix="lift-cycle-"))
        node.get_logger().info(f"Writing lift durability artifacts to {output_dir}")
        runner = node.build_runner(output_dir)
        result = runner.run(output_dir)
        node.get_logger().info(f"Lift cycle test finished with status={result.status}")
        return SUCCESS if result.status == "success" else TEST_FAILED
    except RuntimeError as exc:
        node.get_logger().error(str(exc))
        return CONFIG_ERROR
    except Exception as exc:
        node.get_logger().error(f"internal_error: {exc}")
        return INTERNAL_ERROR
    finally:
        if node._runner_executor is not None:
            node._runner_executor.remove_node(node)
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    sys.exit(main())
