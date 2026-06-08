"""ROS 2 executable that records lift status events only."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from lift_durability_tester.common.event_writer import EventWriter


class LiftEventRecorderNode(Node):
    def __init__(self) -> None:
        super().__init__("lift_event_recorder")
        self.declare_parameter("status_topic", "/lift/status")
        self.declare_parameter("output_dir", "")
        output_dir_param = self.get_parameter("output_dir").value
        self.output_dir = Path(output_dir_param) if output_dir_param else Path(tempfile.mkdtemp(prefix="lift-events-"))
        self.writer = EventWriter(self.output_dir / "events.jsonl")
        self.subscription = self.create_subscription(
            String,
            str(self.get_parameter("status_topic").value),
            self._on_status,
            10,
        )
        self.get_logger().info(f"Recording lift events to {self.output_dir}")

    def _on_status(self, msg: String) -> None:
        self.writer.write("status_update", status=msg.data.strip().lower())

    def close(self) -> None:
        self.writer.close()


def main(args: list[str] | None = None) -> int:
    rclpy.init(args=args)
    node = LiftEventRecorderNode()
    try:
        rclpy.spin(node)
        return 0
    except KeyboardInterrupt:
        return 0
    finally:
        node.close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    sys.exit(main())
