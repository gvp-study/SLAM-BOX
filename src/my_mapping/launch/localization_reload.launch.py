import os
from launch import LaunchDescription
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    # Path to your saved pose graph (No extension needed)
    map_name = "grand_map_graph"
    map_path = os.path.join(os.path.expanduser('~'), 'ros2_ws/src/my_mapping/maps', map_name)

    return LaunchDescription([
        # 1. Start the Physical Lidar (Essential for localization)
        Node(
            package='rplidar_ros',
            executable='rplidar_node',
            name='rplidar_node',
            parameters=[{
                'serial_port': '/dev/ttyUSB0',
                'frame_id': 'laser',
                'angle_compensate': True,
            }]
        ),

        # 2. Static Transforms (Keep your existing geometry)
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            arguments=['0', '0', '0', '0', '0', '0', 'base_footprint', 'laser']
        ),

        # 3. SLAM Toolbox in LOCALIZATION Mode
        Node(
            package='slam_toolbox',
            executable='localization_slam_toolbox_node', # Use localization version
            name='slam_toolbox',
            output='screen',
            parameters=[{
                'use_sim_time': False,
                'odom_frame': 'odom',
                'map_frame': 'map',
                'base_frame': 'base_footprint',
                'scan_topic': '/scan',
                'mode': 'localization', # Set to localization
                'map_file_name': map_path, # Path to your grand_map_graph
                'map_start_pose': [0.0, 0.0, 0.0] # Starting point
            }]
        ),

        # 4. RViz2 for visualization
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2'
        )
    ])
