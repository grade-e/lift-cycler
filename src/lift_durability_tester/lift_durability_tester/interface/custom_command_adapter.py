"""ROS topic adapters for normalized lift commands and statuses.

The default implementation uses std_msgs/String so the package can be smoked
without project-specific message definitions. Project deployments can replace
this file or add another adapter that maps custom messages into the same
LiftCommandClient and LiftStatusMonitor protocols.
"""

from __future__ import annotations

import json
import time
from typing import Any

from std_msgs.msg import String


class RosTopicCommandClient:
    def __init__(
        self,
        node: Any,
        topic: str,
        command_field: str = "command",
        match_timeout_sec: float = 1.0,
    ) -> None:
        self.node = node
        self.command_field = command_field
        self.match_timeout_sec = match_timeout_sec
        self.publisher = node.create_publisher(String, topic, 10)

    def send_command(self, command: str) -> bool:
        deadline = time.monotonic() + self.match_timeout_sec
        while self.publisher.get_subscription_count() == 0 and time.monotonic() < deadline:
            time.sleep(0.01)
        if self.publisher.get_subscription_count() == 0:
            self.node.get_logger().error(f"No lift command subscriber matched for command {command}.")
            return False
        msg = String()
        msg.data = command
        self.publisher.publish(msg)
        return True


class RosTopicStatusMonitor:
    def __init__(self, node: Any, topic: str, status_field: str = "state") -> None:
        self.node = node
        self.status_field = status_field
        self.current_status: str | None = None
        self.subscription = node.create_subscription(String, topic, self._on_status, 10)

    def get_current_status(self) -> str | None:
        return self.current_status

    def _on_status(self, msg: String) -> None:
        self.current_status = self._normalize_status(msg.data)

    def _normalize_status(self, raw: str) -> str:
        text = raw.strip()
        if not text:
            return "unknown"
        if text.startswith("{"):
            try:
                payload = json.loads(text)
            except json.JSONDecodeError:
                return "unknown"
            text = str(payload.get(self.status_field, "unknown"))
        return text.strip().lower()
