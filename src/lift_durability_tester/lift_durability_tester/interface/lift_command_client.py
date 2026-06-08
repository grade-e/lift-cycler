"""Command client protocol."""

from typing import Protocol


class LiftCommandClient(Protocol):
    def send_command(self, command: str) -> bool:
        """Send a normalized lift command."""
