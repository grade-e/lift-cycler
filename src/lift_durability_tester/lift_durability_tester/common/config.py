"""Configuration loading and defaults."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from lift_durability_tester.common.commands import DEFAULT_SEQUENCE
from lift_durability_tester.common.timing import TimingConfig


DEFAULT_CONFIG: dict[str, Any] = {
    "lift": {
        "states": ["down", "middle", "up", "unknown", "error"],
        "commands": {
            "up": {
                "enabled": True,
                "target": "up",
                "valid_start_states": ["down", "middle"],
                "expected_paths": [["down", "middle", "up"], ["down", "up"], ["middle", "up"]],
                "optional_states": ["middle"],
                "middle_required": False,
            },
            "down": {
                "enabled": True,
                "target": "down",
                "valid_start_states": ["up", "middle"],
                "expected_paths": [["up", "middle", "down"], ["up", "down"], ["middle", "down"]],
                "optional_states": ["middle"],
                "middle_required": False,
            },
            "middle": {
                "enabled": False,
                "target": "middle",
                "valid_start_states": ["up", "down"],
                "expected_paths": [["up", "middle"], ["down", "middle"]],
                "optional_states": [],
                "middle_required": False,
            },
        },
    },
    "test": {
        "repeat_count": 100,
        "sequence": DEFAULT_SEQUENCE,
        "timing": {
            "command_ack_timeout_sec": 1.0,
            "first_transition_timeout_sec": 3.0,
            "target_reach_timeout_sec": 10.0,
            "settle_time_sec": 0.5,
            "status_stable_time_sec": 0.3,
            "status_timeout_sec": 1.0,
            "poll_interval_sec": 0.05,
        },
        "failure_policy": {
            "stop_on_first_failure": True,
            "continue_on_warning": True,
            "max_allowed_failures": 0,
        },
    },
    "safety": {
        "final_state": "down",
        "return_to_final_state_on_success": True,
        "return_to_final_state_on_failure": False,
    },
    "interface": {
        "command": {
            "mode": "topic",
            "topic": "/lift/command",
            "message_type": "std_msgs/String",
            "command_field": "command",
        },
        "status": {
            "mode": "topic",
            "topic": "/lift/status",
            "message_type": "std_msgs/String",
            "status_field": "state",
        },
    },
}


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def load_config(path: str | None = None) -> dict[str, Any]:
    if not path:
        return copy.deepcopy(DEFAULT_CONFIG)
    config_path = Path(path)
    text = config_path.read_text(encoding="utf-8")
    if config_path.suffix.lower() == ".json":
        loaded = json.loads(text)
    else:
        try:
            import yaml
        except ImportError as exc:
            raise RuntimeError("YAML config requires PyYAML; use JSON or install python3-yaml") from exc
        loaded = yaml.safe_load(text) or {}
    return deep_merge(DEFAULT_CONFIG, loaded)


def timing_from_config(config: dict[str, Any]) -> TimingConfig:
    values = config.get("test", {}).get("timing", {})
    return TimingConfig(**{k: values[k] for k in values if k in TimingConfig.__dataclass_fields__})
