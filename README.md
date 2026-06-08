# lift-cycler

ROS 2 workspace containing `lift_durability_tester`, an external worker for
lift up/down durability cycle tests and transition diagnosis.

## Build and Test

```bash
colcon build --packages-select lift_durability_tester
colcon test --packages-select lift_durability_tester
colcon test-result --verbose
```

## Smoke Test

Start the mock controller:

```bash
source /opt/ros/jazzy/setup.zsh
source install/setup.zsh
ros2 run lift_durability_tester mock_lift_controller
```

Run a 3-cycle test in another shell:

```bash
source /opt/ros/jazzy/setup.zsh
source install/setup.zsh
ros2 run lift_durability_tester lift_cycle_tester --ros-args \
  -p repeat_count:=3 \
  -p output_dir:=/tmp/lift-cycle-smoke
```

Artifacts are written to `output_dir`:

- `result.json`
- `events.jsonl`
- `cycles.csv`
- `summary.txt`
