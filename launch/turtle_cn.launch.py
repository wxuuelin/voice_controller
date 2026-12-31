from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='turtlesim',
            executable='turtlesim_node',
            name='turtlesim',
            output='screen'
        ),
        Node(
            package='voice_controller',
            executable='voice_node',
            name='voice_command',
            output='screen'
        ),
        Node(
            package='voice_controller',
            executable='llm_chat_node',
            name='llm_chat_node',
            output='screen'
        )
    ])