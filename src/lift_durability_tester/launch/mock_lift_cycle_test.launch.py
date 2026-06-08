from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument("repeat_count", default_value="3"),
            DeclareLaunchArgument("output_dir", default_value="/tmp/lift-cycle-smoke"),
            DeclareLaunchArgument("include_middle", default_value="true"),
            Node(
                package="lift_durability_tester",
                executable="mock_lift_controller",
                name="mock_lift_controller",
                output="screen",
                parameters=[{"include_middle": LaunchConfiguration("include_middle")}],
            ),
            Node(
                package="lift_durability_tester",
                executable="lift_cycle_tester",
                name="lift_cycle_tester",
                output="screen",
                parameters=[
                    {
                        "repeat_count": LaunchConfiguration("repeat_count"),
                        "output_dir": LaunchConfiguration("output_dir"),
                        "target_reach_timeout_sec": 3.0,
                        "settle_time_sec": 0.1,
                        "status_stable_time_sec": 0.1,
                    }
                ],
            ),
        ]
    )
