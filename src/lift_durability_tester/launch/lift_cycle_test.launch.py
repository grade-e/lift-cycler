from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument("repeat_count", default_value="100"),
            DeclareLaunchArgument("output_dir", default_value=""),
            DeclareLaunchArgument("command_topic", default_value="/lift/command"),
            DeclareLaunchArgument("status_topic", default_value="/lift/status"),
            Node(
                package="lift_durability_tester",
                executable="lift_cycle_tester",
                name="lift_cycle_tester",
                output="screen",
                parameters=[
                    {
                        "repeat_count": LaunchConfiguration("repeat_count"),
                        "output_dir": LaunchConfiguration("output_dir"),
                        "command_topic": LaunchConfiguration("command_topic"),
                        "status_topic": LaunchConfiguration("status_topic"),
                    }
                ],
            ),
        ]
    )
