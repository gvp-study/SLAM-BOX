from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        # ---------------------------------------------------------
        # 1. THE DIGITAL GLUE (Static Transform)
        # ---------------------------------------------------------
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='lidar_tf_publisher',
            arguments=['0.2', '0.0', '0.2', '0.0', '0.0', '0.0', 'base_link', 'front_3d_lidar'],
            output='screen'
        ),

        # ---------------------------------------------------------
        # 2. THE CONVERTER (Pointcloud -> LaserScan)
        # ---------------------------------------------------------
        Node(
            package='pointcloud_to_laserscan',
            executable='pointcloud_to_laserscan_node',
            name='pointcloud_to_laserscan',
            parameters=[{
                'use_sim_time': True,
                'target_frame': 'base_link',
                'transform_tolerance': 0.05,
                'min_height': 0.05,
                'max_height': 1.0,
                'angle_min': -3.14159,
                'angle_max': 3.14159,
                'angle_increment': 0.0087,
                'scan_time': 0.0333,
                'range_min': 0.45,
                'range_max': 100.0,
                'use_inf': True,
                'reliability_policy': 'reliable'
            }],
            remappings=[
                ('cloud_in', '/front_3d_lidar/lidar_points')
            ],
            output='screen'
        ),

        # ---------------------------------------------------------
        # 3. THE MAPPER (SLAM Toolbox)
        # ---------------------------------------------------------
        Node(
            package='slam_toolbox',
            executable='async_slam_toolbox_node',
            name='slam_toolbox',
            parameters=[{
                'use_sim_time': True,
                'base_frame': 'base_link',
                'odom_frame': 'odom',
                'map_frame': 'map',
                'scan_topic': '/scan',
                'mode': 'mapping',
                # The Critical QoS Fix for "Best Effort"
                'qos_overrides./scan.subscription.reliability': 'best_effort'
            }],
            output='screen'
        ),

        # ---------------------------------------------------------
        # 4. THE ALARM CLOCK (Lifecycle Manager)
        # ---------------------------------------------------------
        # This automatically transitions SLAM from "Unconfigured" to "Active"
        Node(
            package='nav2_lifecycle_manager',
            executable='lifecycle_manager',
            name='lifecycle_manager_slam',
            output='screen',
            parameters=[{
                'use_sim_time': True,
                'autostart': True,
                'node_names': ['slam_toolbox'],
                'bond_timeout': 20.0  # <--- THIS IS THE FIX (Default is 4.0)
            }]
        )
    ])

