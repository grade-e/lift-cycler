# Platform Inspector Integration

`platform-inspector` should run this package as an external worker instead of embedding lift control logic.

Recommended execution model:

```text
platform-inspector
  -> ExternalLiftDurabilityTask
  -> ros2 run lift_durability_tester lift_cycle_tester --ros-args ...
  -> collect output_dir/result.json and related artifacts
```

Required parameters:

- `repeat_count`
- `sequence`
- `command_topic`
- `status_topic`
- `output_dir`
- timing parameters
- safety final-state parameters

Required artifacts:

- `result.json`
- `events.jsonl`
- `cycles.csv`
- `summary.txt`

Exit codes:

- `0`: success
- `2`: test failed with diagnosis
- `3`: config error
- `10`: internal error

Safety:

- Do not start from `unknown` or `error`.
- Stop on command send failure, transition timeout, target timeout, or error state.
- Keep final-state return policy configurable per robot profile.
