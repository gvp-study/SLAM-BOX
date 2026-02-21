import os
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    pkg_nav2_bringup = get_package_share_directory('nav2_bringup')
    pkg_my_mapping = get_package_share_directory('my_mapping')
    params_file = os.path.join(pkg_my_mapping, 'config', 'mapper_params.yaml')
    ekf_params_file = os.path.join(pkg_my_mapping, 'config', 'ekf_params.yaml')

    # Back to pointcloud conversion
    pointcloud_to_laserscan = Node(
        package='pointcloud_to_laserscan',
        executable='pointcloud_to_laserscan_node',
        name='pointcloud_to_laserscan',
        remappings=[
            ('cloud_in', '/front_3d_lidar/lidar_points'),
            ('scan', '/scan_raw')
        ],
        parameters=[{
            'use_sim_time': True,
            'target_frame': '',
            'min_height': -0.5,
            'max_height': 0.5,
            'range_min': 0.15,
            'range_max': 12.0,  # Match A1M8
            'use_inf': True,
        }],
        output='screen'
    )
    
    pc2laser = Node(
        package='my_mapping',
        executable='pc2laser',
        name='pc2laser',
        output='screen',
        parameters=[{'use_sim_time': True}]
        # No remapping - subscribes to /scan_raw by default
    )
    
    # --- EKF: Fuse odom + IMU -> /odom_ekf ---
    ekf_node = Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_filter_node',
        output='screen',
        parameters=[ekf_params_file],
        remappings=[
            ('/odometry/filtered', '/odom'),  # EKF output goes directly to /odom
        ]
    )

    # --- Odom relay: chassis/odom -> /odom_raw (handles QoS) ---
    odom_relay = Node(
        package='my_mapping',
        executable='odom_relay',
        name='odom_relay',
        output='screen',
        parameters=[{'use_sim_time': True}]
    )

    # --- Nav2 with SLAM ---
    nav2_bringup_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_nav2_bringup, 'launch', 'bringup_launch.py')),
        launch_arguments={
            'use_sim_time': 'true',
            'autostart': 'true',
            'params_file': params_file,
            'slam': 'True',
        }.items()
    )

    # --- RViz ---
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', os.path.join(pkg_nav2_bringup, 'rviz', 'nav2_default_view.rviz')],
        parameters=[{'use_sim_time': True}]
    )

    return LaunchDescription([
        pointcloud_to_laserscan,  # Back in
        pc2laser,
        odom_relay,         # chassis/odom -> /odom_raw
        #ekf_node,           # odom_raw + IMU -> /odom_ekf
        nav2_bringup_cmd,
        rviz_node
    ])

