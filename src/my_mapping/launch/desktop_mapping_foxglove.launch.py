import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    # Paths to packages
    my_mapping_dir = get_package_share_directory('my_mapping')
    foxglove_bridge_dir = get_package_share_directory('foxglove_bridge')
    
    # 1. Existing Mapping Launch (Your original logic)
    mapping_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(my_mapping_dir, 'launch', 'desktop_mapping.launch.py')
        )
    )

    # 2. Foxglove Bridge
    foxglove_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(foxglove_bridge_dir, 'launch', 'foxglove_bridge_launch.xml')
        )
    )

    # 3. RPLiDAR Node (USB 0)
    rplidar_node = Node(
        package='rplidar_ros',
        executable='rplidar_node',
        name='rplidar_node',
        parameters=[{
            'serial_port': '/dev/ttyUSB0',
            'serial_baudrate': 115200,
            'frame_id': 'laser_frame',
            'angle_compensate': True,
        }],
        output='screen'
    )

    # 4. Yahboom IMU Node (USB 1)
    imu_node = Node(
        package='my_mapping',
        executable='yahboom_imu',
        name='yahboom_imu_node',
        parameters=[{
            'port': '/dev/ttyUSB1',
            'model': '10axis',
        }],
        output='screen'
    )

    return LaunchDescription([
        rplidar_node,
        imu_node,
        mapping_launch,
        foxglove_launch
    ])


