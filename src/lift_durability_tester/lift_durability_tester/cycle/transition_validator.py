"""Config-driven lift transition validator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CommandTransitionModel:
    name: str
    enabled: bool
    target: str
    valid_start_states: list[str]
    expected_paths: list[list[str]]
    optional_states: list[str]
    middle_required: bool = False

    @classmethod
    def from_config(cls, name: str, config: dict[str, Any]) -> "CommandTransitionModel":
        return cls(
            name=name,
            enabled=bool(config.get("enabled", True)),
            target=str(config["target"]),
            valid_start_states=list(config.get("valid_start_states", [])),
            expected_paths=[list(path) for path in config.get("expected_paths", [])],
            optional_states=list(config.get("optional_states", [])),
            middle_required=bool(config.get("middle_required", False)),
        )

    def allowed_paths(self) -> list[list[str]]:
        if not self.middle_required:
            return self.expected_paths
        return [path for path in self.expected_paths if "middle" in path]


class TransitionValidator:
    def __init__(self, lift_config: dict[str, Any]) -> None:
        self.states = list(lift_config.get("states", []))
        self.commands = {
            name: CommandTransitionModel.from_config(name, command_config)
            for name, command_config in lift_config.get("commands", {}).items()
        }

    def model_for(self, command: str) -> CommandTransitionModel:
        if command not in self.commands:
            raise ValueError(f"unknown command: {command}")
        model = self.commands[command]
        if not model.enabled:
            raise ValueError(f"command is disabled: {command}")
        return model

    def validate_initial(self, command: str, state: str) -> tuple[bool, str | None, str | None]:
        model = self.model_for(command)
        if state not in model.valid_start_states:
            return (
                False,
                "invalid_initial_state",
                f"Command {command} cannot start from state {state}.",
            )
        return True, None, None

    def validate_observed_path(self, command: str, path: list[str]) -> tuple[bool, str | None, str | None]:
        model = self.model_for(command)
        allowed_paths = model.allowed_paths()
        if any(self._is_prefix(path, expected) for expected in allowed_paths):
            return True, None, None

        latest = path[-1] if path else "unknown"
        if latest in {"unknown", "error"}:
            return False, "unexpected_transition", f"Lift entered {latest} during {command} command."

        if len(path) >= 2 and self._looks_like_reverse(command, path[-2], latest):
            return (
                False,
                "reverse_transition",
                f"Reverse transition during {command}: {path[-2]} -> {latest}.",
            )

        if len(path) >= 3 and latest in path[:-1]:
            return False, "state_chatter", f"State returned to {latest} during {command} command."

        return (
            False,
            "unexpected_transition",
            f"Unexpected transition path during {command}: {'>'.join(path)}.",
        )

    def target_for(self, command: str) -> str:
        return self.model_for(command).target

    def optional_states_for(self, command: str) -> set[str]:
        return set(self.model_for(command).optional_states)

    @staticmethod
    def _is_prefix(observed: list[str], expected: list[str]) -> bool:
        if len(observed) > len(expected):
            return False
        return observed == expected[: len(observed)]

    @staticmethod
    def _looks_like_reverse(command: str, previous: str, latest: str) -> bool:
        if command == "up":
            return previous in {"middle", "up"} and latest == "down"
        if command == "down":
            return previous in {"middle", "down"} and latest == "up"
        return False
