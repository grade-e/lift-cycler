# Architecture

`lift_durability_tester` is an external worker package for lift durability and diagnosis.

The core runner is isolated from ROS message details:

- `LiftCycleRunner` executes repeat cycles and writes artifacts.
- `TransitionValidator` validates observed paths against config-defined command models.
- `LiftCommandClient` sends normalized commands.
- `LiftStatusMonitor` returns normalized statuses.
- `RosTopicCommandClient` and `RosTopicStatusMonitor` are the default `std_msgs/String` ROS adapters.

This keeps lift durability logic independent from project-specific command messages.
