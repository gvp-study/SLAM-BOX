import os
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    return LaunchDescription([
        
        # 1. Start the Physical Lidar (RPLidar A1)
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource([
                FindPackageShare('rplidar_ros'), '/launch/rplidar_a1_launch.py'
            ]),
            launch_arguments={'serial_port': '/dev/ttyUSB0'}.items()
        ),

        # 2. START YOUR CUSTOM YAHBOOM IMU DRIVER
        Node(
            package='my_mapping',
            executable='yahboom_imu',
            name='yahboom_imu_node',
            output='screen'
        ),

        # 3. Dynamic Laser Odometry
        Node(
            package='rf2o_laser_odometry',
            executable='rf2o_laser_odometry_node',
            name='rf2o_laser_odometry',
            output='screen',
            parameters=[{
                'laser_scan_topic': '/scan',
                'odom_topic': '/odom',
                'publish_tf': True,
                'base_frame_id': 'base_footprint',
                'odom_frame_id': 'odom',
                'init_pose_from_topic': '',
                'freq': 20.0
            }]
        ),

        # 4. Mount the Lidar to the Chassis (base_footprint -> laser)
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='mount_lidar',
            arguments=['0', '0', '0', '0', '0', '0', 'base_footprint', 'laser']
        ),

        # 5. MOUNT THE IMU TO THE CHASSIS (base_footprint -> imu_link)
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='mount_imu',
            arguments=['0', '0', '0', '0', '0', '0', 'base_footprint', 'imu_link']
        ),

        # 6. Start the SLAM Toolbox (The Brains)
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource([
                FindPackageShare('slam_toolbox'), '/launch/online_async_launch.py'
            ]),
            launch_arguments={
                'use_sim_time': 'False',
                'slam_params_file': [FindPackageShare('my_mapping'), '/config/desk_mapper_params.yaml']
            }.items()
        ),

        # 7. Start RViz2 (The Eyes)
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen'
        )
    ])
