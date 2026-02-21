import os
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument, ExecuteProcess
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch.substitutions import LaunchConfiguration
from launch.actions import SetEnvironmentVariable

def generate_launch_description():
    # Define paths (same style as your original file)
    my_mapping_share = FindPackageShare('my_mapping')
    
    return LaunchDescription([
        
        # 1. Start the Physical Lidar (RPLidar A1) - HARDCODED USB0
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource([
                FindPackageShare('rplidar_ros'), '/launch/rplidar_a1_launch.py'
            ]),
            launch_arguments={'serial_port': '/dev/ttyUSB0'}.items()
        ),

        # 2. Your YAHBOOM IMU DRIVER
        Node(
            package='my_mapping',
            executable='yahboom_imu',
            name='yahboom_imu_node',
            output='screen',
            respawn=True
        ),

        # 3. Dynamic Laser Odometry (rf2o)
        Node(
            package='rf2o_laser_odometry',
            executable='rf2o_laser_odometry_node',
            name='rf2o_laser_odometry',
            output='screen',
            parameters=[{
                'laser_scan_topic': '/scan',
                'odom_topic': '/odom_raw',
#                'publish_tf': False,
                'publish_tf': True,
                'base_frame_id': 'base_footprint',
                'odom_frame_id': 'odom',
                'init_pose_from_topic': '',
                'freq': 10.0
            }]
        ),

        # 4. Mount the Lidar to the Chassis
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='mount_lidar',
            arguments=['0', '0', '0', '0', '0', '0', 'base_footprint', 'laser']
        ),

        # 5. Mount the IMU to the Chassis
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='mount_imu',
            arguments=['0', '0', '0', '0', '0', '0', 'base_footprint', 'imu_link']
        ),

        # 6. Start SLAM Toolbox (ONLY supported args)
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource([
                FindPackageShare('slam_toolbox'), '/launch/online_async_launch.py'
            ]),
            launch_arguments={
                'use_sim_time': 'False',
                'slam_params_file': [my_mapping_share, '/config/desk_mapper_params.yaml'],
            }.items()
        ),

        # 7. Foxglove Bridge
        Node(
            package='foxglove_bridge',
            executable='foxglove_bridge',
            name='foxglove_bridge',
            parameters=[{'port': 8765}]
        ),

        # 8. RViz2
        SetEnvironmentVariable(name='__NV_PRIME_RENDER_OFFLOAD', value='1'),
        SetEnvironmentVariable(name='__GLX_VENDOR_LIBRARY_NAME', value='nvidia'),
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen'
        ),
        
        # 9. IMU Covariance fixer node
        Node(
            package='my_mapping',
            executable='imu_cov_fixer',
            name='imu_cov_fixer',
            output='screen',
            parameters=[{
                'input_topic': '/imu_raw_stream',
                'output_topic': '/imu/data',
                'orientation_cov': 1.00,
                'angular_vel_cov': 0.02,
                'linear_acc_cov': 0.1
            }]
        ),

        # 10. EKF node
        Node(
            package='robot_localization',
            executable='ekf_node',
            name='ekf_filter_node',
            output='screen',
            parameters=[[my_mapping_share, '/config/ekf.yaml']]
        ),

        # 11. SLAM Box Phone UI
        ExecuteProcess(
            cmd=[
                'bash', '-lc',
                'source ~/ros_env/bin/activate && '
                'source ~/ros2_ws/install/setup.bash && '
                'python3 ~/.openclaw/workspace/slambox/app.py'
            ],
            output='screen'
        ),
    ])
