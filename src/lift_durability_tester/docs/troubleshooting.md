# Troubleshooting

Common error codes:

- `command_send_failed`: command adapter could not publish or call the command interface.
- `status_timeout`: no status was received before the precheck timeout.
- `invalid_initial_state`: command was requested from a disallowed start state.
- `no_transition`: status did not change after a command.
- `target_timeout`: target state was not reached before timeout.
- `stuck_at_middle`: lift reached optional `middle` but did not reach target.
- `unexpected_transition`: observed path does not match any configured path.
- `reverse_transition`: motion appears to move opposite to the requested command.
- `state_chatter`: status returned to an earlier state during a command.
- `unstable_target`: target state was reached but did not remain stable.
- `final_state_mismatch`: configured final state could not be reached.
- `internal_error`: unhandled runtime error.
