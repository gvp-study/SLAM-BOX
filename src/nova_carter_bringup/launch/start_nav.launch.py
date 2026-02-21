import os
from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    pkg_share = get_package_share_directory('nova_carter_bringup')
    
    # HARDCODED ABSOLUTE PATH to your golden params
    params_file = '/home/gvp/ros2_ws/src/nova_carter_bringup/params/golden_params.yaml'
    
    # RViz Config
    rviz_config_path = os.path.join(pkg_share, 'rviz', 'nav.rviz')

    # Common Lifecycle Nodes (No Collision Monitor!)
    nav_lifecycle_nodes = [
        'controller_server',
        'planner_server',
        'bt_navigator',
        'waypoint_follower',
        'velocity_smoother',
        'smoother_server',
        'behavior_server'
    ]
    
    loc_lifecycle_nodes = ['map_server', 'amcl']

    return LaunchDescription([
        # 0. THE BRIDGE (Map -> Odom)
        # This fixes the "Missing Transform" error by locking map to odom.
        # Note: This overrides AMCL's correction. If you want AMCL to work later, 
        # you might need to remove this, but for testing Nav, this is perfect.
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='map_to_odom',
            arguments=['0', '0', '0', '0', '0', '0', 'map', 'odom'],
            output='screen'
        ),

        # 1. TF Publisher (Base -> Lidar)
        Node(
            package='tf2_ros',
            executable='static_transform_publisher',
            name='lidar_tf_publisher',
            arguments=['0.2', '0.0', '0.2', '0.0', '0.0', '0.0', 'base_link', 'front_3d_lidar'],
            output='screen'
        ),

        # 2. Pointcloud to LaserScan
        Node(
            package='pointcloud_to_laserscan',
            executable='pointcloud_to_laserscan_node',
            name='pointcloud_to_laserscan',
            parameters=[params_file],
            remappings=[('cloud_in', '/front_3d_lidar/lidar_points')],
            output='screen'
        ),

        # 3. LOCALIZATION NODES
        Node(
            package='nav2_map_server',
            executable='map_server',
            name='map_server',
            output='screen',
            parameters=[params_file]
        ),
        Node(
            package='nav2_amcl',
            executable='amcl',
            name='amcl',
            output='screen',
            parameters=[params_file]
        ),
        Node(
            package='nav2_lifecycle_manager',
            executable='lifecycle_manager',
            name='lifecycle_manager_localization',
            output='screen',
            parameters=[{'use_sim_time': True},
                        {'autostart': True},
                        {'bond_timeout': 60.0},
                        {'node_names': loc_lifecycle_nodes}]
        ),

        # 4. NAVIGATION NODES (Manual Mode - No Collision Monitor)
        Node(
            package='nav2_controller',
            executable='controller_server',
            output='screen',
            parameters=[params_file]
        ),
        Node(
            package='nav2_smoother',
            executable='smoother_server',
            name='smoother_server',
            output='screen',
            parameters=[params_file]
        ),
        Node(
            package='nav2_planner',
            executable='planner_server',
            name='planner_server',
            output='screen',
            parameters=[params_file]
        ),
        Node(
            package='nav2_behaviors',
            executable='behavior_server',
            name='behavior_server',
            output='screen',
            parameters=[params_file]
        ),
        Node(
            package='nav2_bt_navigator',
            executable='bt_navigator',
            name='bt_navigator',
            output='screen',
            parameters=[params_file]
        ),
        Node(
            package='nav2_waypoint_follower',
            executable='waypoint_follower',
            name='waypoint_follower',
            output='screen',
            parameters=[params_file]
        ),
        Node(
            package='nav2_velocity_smoother',
            executable='velocity_smoother',
            name='velocity_smoother',
            output='screen',
            parameters=[params_file]
        ),
        
        # 5. LIFECYCLE MANAGER (Navigation)
        Node(
            package='nav2_lifecycle_manager',
            executable='lifecycle_manager',
            name='lifecycle_manager_navigation',
            output='screen',
            parameters=[{'use_sim_time': True},
                        {'autostart': True},
                        {'bond_timeout': 60.0},
                        {'node_names': nav_lifecycle_nodes}]
        ),

        # 6. RVIZ
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            arguments=['-d', rviz_config_path],
            parameters=[{'use_sim_time': True}],
            output='screen'
        )
    ])
