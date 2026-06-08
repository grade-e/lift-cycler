"""Smoke-test mock lift controller."""

from __future__ import annotations

import sys

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class MockLiftController(Node):
    def __init__(self) -> None:
        super().__init__("mock_lift_controller")
        self.declare_parameter("command_topic", "/lift/command")
        self.declare_parameter("status_topic", "/lift/status")
        self.declare_parameter("initial_state", "down")
        self.declare_parameter("include_middle", True)
        self.declare_parameter("transition_delay_sec", 0.2)
        self.declare_parameter("target_delay_sec", 0.4)
        self.declare_parameter("target_timeout_commands", [""])

        self.current_state = str(self.get_parameter("initial_state").value)
        self.include_middle = bool(self.get_parameter("include_middle").value)
        self.transition_delay_sec = float(self.get_parameter("transition_delay_sec").value)
        self.target_delay_sec = float(self.get_parameter("target_delay_sec").value)
        self.target_timeout_commands = {
            str(command).strip().lower()
            for command in self.get_parameter("target_timeout_commands").value
            if str(command).strip()
        }

        self.publisher = self.create_publisher(String, str(self.get_parameter("status_topic").value), 10)
        self.subscription = self.create_subscription(
            String,
            str(self.get_parameter("command_topic").value),
            self._on_command,
            10,
        )
        self.status_timer = self.create_timer(0.2, self._publish_status)
        self._publish_status()

    def _on_command(self, msg: String) -> None:
        command = msg.data.strip().lower()
        if command not in {"up", "down", "middle"}:
            self.get_logger().warn(f"ignoring unknown command: {command}")
            return
        if command in self.target_timeout_commands:
            if self.include_middle and command in {"up", "down"}:
                self._schedule_state("middle", self.transition_delay_sec)
            return
        target = command
        if self.include_middle and target in {"up", "down"} and self.current_state != "middle":
            self._schedule_state("middle", self.transition_delay_sec)
            self._schedule_state(target, self.target_delay_sec)
        else:
            self._schedule_state(target, self.transition_delay_sec)

    def _schedule_state(self, state: str, delay_sec: float) -> None:
        timer = None

        def fire() -> None:
            self.current_state = state
            self._publish_status()
            if timer is not None:
                timer.cancel()

        timer = self.create_timer(delay_sec, fire)

    def _publish_status(self) -> None:
        msg = String()
        msg.data = self.current_state
        self.publisher.publish(msg)


def main(args: list[str] | None = None) -> int:
    rclpy.init(args=args)
    node = MockLiftController()
    try:
        rclpy.spin(node)
        return 0
    except KeyboardInterrupt:
        return 0
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    sys.exit(main())
