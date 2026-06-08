"""Status monitor protocol."""

from typing import Protocol


class LiftStatusMonitor(Protocol):
    def get_current_status(self) -> str | None:
        """Return the latest normalized lift status, or None if no status was received."""
