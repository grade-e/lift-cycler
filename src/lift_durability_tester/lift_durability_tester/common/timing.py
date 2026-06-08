"""Timing configuration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class TimingConfig:
    command_ack_timeout_sec: float = 1.0
    first_transition_timeout_sec: float = 3.0
    target_reach_timeout_sec: float = 10.0
    settle_time_sec: float = 0.5
    status_stable_time_sec: float = 0.3
    status_timeout_sec: float = 1.0
    poll_interval_sec: float = 0.05
