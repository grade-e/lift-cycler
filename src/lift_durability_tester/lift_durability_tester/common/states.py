"""Lift state constants."""

UP = "up"
MIDDLE = "middle"
DOWN = "down"
UNKNOWN = "unknown"
ERROR = "error"

DEFAULT_STATES = [DOWN, MIDDLE, UP, UNKNOWN, ERROR]
TERMINAL_ERROR_STATES = {ERROR, UNKNOWN}
