#!/usr/bin/env python3
"""
Launch file for PB-DSA (Priority-Based Dynamic Sorting Algorithm) system
Launches all nodes required for AGV fleet management
"""

from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    """Generate launch description for PB-DSA system"""
    
    # Launch arguments
    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='Use simulation time'
    )
    
    # Task Dispatcher Node
    task_dispatcher_node = Node(
        package='pb_dsa_algorithm',
        executable='task_dispatcher',
        name='task_dispatcher',
        output='screen',
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time'),
        }]
    )
    
    # AGV Fleet Manager Node
    agv_fleet_manager_node = Node(
        package='pb_dsa_algorithm',
        executable='agv_fleet_manager',
        name='agv_fleet_manager',
        output='screen',
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time'),
        }]
    )
    
    # Route Planner Node
    route_planner_node = Node(
        package='pb_dsa_algorithm',
        executable='route_planner',
        name='route_planner',
        output='screen',
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time'),
        }]
    )
    
    # Battery Manager Node
    battery_manager_node = Node(
        package='pb_dsa_algorithm',
        executable='battery_manager',
        name='battery_manager',
        output='screen',
        parameters=[{
            'use_sim_time': LaunchConfiguration('use_sim_time'),
        }]
    )
    
    return LaunchDescription([
        use_sim_time_arg,
        task_dispatcher_node,
        agv_fleet_manager_node,
        route_planner_node,
        battery_manager_node,
    ])

