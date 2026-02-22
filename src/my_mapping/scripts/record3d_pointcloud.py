#!/usr/bin/env python3
"""
Record3D → ROS2 PointCloud2 visualizer
Projects iPhone depth+RGB into a colored 3D point cloud.

Topics:
  /camera/points  (sensor_msgs/PointCloud2, XYZRGB)
  /camera/pose    (geometry_msgs/PoseStamped)
  /tf             (map → camera_link)
"""

import numpy as np
import struct
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import PointCloud2, PointField
from geometry_msgs.msg import PoseStamped, TransformStamped
from std_msgs.msg import Header
from tf2_ros import TransformBroadcaster
from record3d import Record3DStream
from threading import Event


class Record3DPointCloud(Node):
    def __init__(self):
        super().__init__('record3d_pointcloud')

        self.declare_parameter('device_index', 0)
        self.declare_parameter('frame_id', 'camera_link')
        self.declare_parameter('parent_frame_id', 'map')
        self.declare_parameter('downsample', 2)  # skip every N pixels

        self.dev_idx = self.get_parameter('device_index').value
        self.frame_id = self.get_parameter('frame_id').value
        self.parent_frame_id = self.get_parameter('parent_frame_id').value
        self.downsample = self.get_parameter('downsample').value

        self.pc_pub = self.create_publisher(PointCloud2, '/camera/points', 5)
        self.pose_pub = self.create_publisher(PoseStamped, '/camera/pose', 10)
        self.tf_broadcaster = TransformBroadcaster(self)

        self.event = Event()
        self.session = None
        self.frame_count = 0
        self.running = True

        self.connect_to_device()

        # Use a thread for frame processing
        from threading import Thread
        self.frame_thread = Thread(target=self.frame_loop, daemon=True)
        self.frame_thread.start()

        self.get_logger().info('Record3D PointCloud node started!')

    def connect_to_device(self):
        self.get_logger().info('Searching for Record3D devices...')
        devs = Record3DStream.get_connected_devices()
        self.get_logger().info(f'{len(devs)} device(s) found')

        if len(devs) <= self.dev_idx:
            raise RuntimeError('No Record3D device found.')

        dev = devs[self.dev_idx]
        self.get_logger().info(f'Connecting to UDID: {dev.udid}')

        self.session = Record3DStream()
        self.session.on_new_frame = self.on_new_frame
        self.session.on_stream_stopped = self.on_stream_stopped
        self.session.connect(dev)
        self.get_logger().info('Connected!')

    def on_new_frame(self):
        self.event.set()

    def on_stream_stopped(self):
        self.get_logger().warn('Stream stopped!')
        self.running = False

    def frame_loop(self):
        while self.running:
            if not self.event.wait(timeout=2.0):
                continue
            self.event.clear()

            try:
                depth = self.session.get_depth_frame()
                rgb = self.session.get_rgb_frame()
                intrinsics = self.session.get_intrinsic_mat()
                camera_pose = self.session.get_camera_pose()
            except Exception as e:
                self.get_logger().warn(f'Frame error: {e}')
                continue

            self.frame_count += 1
            now = self.get_clock().now().to_msg()

            # Resize RGB to match depth resolution
            depth_h, depth_w = depth.shape[:2]
            rgb_h, rgb_w = rgb.shape[:2]

            # Simple nearest-neighbor downsample of RGB to depth size
            row_idx = np.linspace(0, rgb_h - 1, depth_h).astype(int)
            col_idx = np.linspace(0, rgb_w - 1, depth_w).astype(int)
            rgb_small = rgb[np.ix_(row_idx, col_idx)]

            # Get intrinsics scaled to depth resolution
            fx = float(intrinsics.fx) * depth_w / rgb_w
            fy = float(intrinsics.fy) * depth_h / rgb_h
            cx = float(intrinsics.tx) * depth_w / rgb_w
            cy = float(intrinsics.ty) * depth_h / rgb_h

            # Downsample for performance
            ds = self.downsample
            depth_ds = depth[::ds, ::ds]
            rgb_ds = rgb_small[::ds, ::ds]
            h, w = depth_ds.shape[:2]

            # Create pixel coordinate grids
            u = np.arange(0, depth_w, ds).astype(np.float32)
            v = np.arange(0, depth_h, ds).astype(np.float32)
            u, v = np.meshgrid(u, v)

            # Project to 3D
            z = depth_ds.astype(np.float32)
            valid = z > 0.01  # filter out invalid depth

            x = (u - cx) * z / fx
            y = (v - cy) * z / fy

            # Flatten valid points
            x = x[valid]
            y = y[valid]
            z = z[valid]
            r = rgb_ds[valid, 0].astype(np.uint8)
            g = rgb_ds[valid, 1].astype(np.uint8)
            b = rgb_ds[valid, 2].astype(np.uint8)

            n_points = len(x)
            if n_points == 0:
                continue

            # Build PointCloud2 (XYZRGB)
            # Pack RGB into a single float32 (ROS convention)
            rgb_packed = np.zeros(n_points, dtype=np.uint32)
            rgb_packed = (r.astype(np.uint32) << 16) | (g.astype(np.uint32) << 8) | b.astype(np.uint32)
            rgb_float = rgb_packed.view(np.float32)

            # Interleave XYZRGB
            points = np.zeros((n_points, 4), dtype=np.float32)
            points[:, 0] = x
            points[:, 1] = y
            points[:, 2] = z
            points[:, 3] = rgb_float

            pc_msg = PointCloud2()
            pc_msg.header = Header(stamp=now, frame_id=self.frame_id)
            pc_msg.height = 1
            pc_msg.width = n_points
            pc_msg.fields = [
                PointField(name='x', offset=0, datatype=PointField.FLOAT32, count=1),
                PointField(name='y', offset=4, datatype=PointField.FLOAT32, count=1),
                PointField(name='z', offset=8, datatype=PointField.FLOAT32, count=1),
                PointField(name='rgb', offset=12, datatype=PointField.FLOAT32, count=1),
            ]
            pc_msg.is_bigendian = False
            pc_msg.point_step = 16
            pc_msg.row_step = 16 * n_points
            pc_msg.data = points.tobytes()
            pc_msg.is_dense = True
            self.pc_pub.publish(pc_msg)

            # Pose + TF
            pose_msg = PoseStamped()
            pose_msg.header = Header(stamp=now, frame_id=self.parent_frame_id)
            pose_msg.pose.position.x = float(camera_pose.tx)
            pose_msg.pose.position.y = float(camera_pose.ty)
            pose_msg.pose.position.z = float(camera_pose.tz)
            pose_msg.pose.orientation.x = float(camera_pose.qx)
            pose_msg.pose.orientation.y = float(camera_pose.qy)
            pose_msg.pose.orientation.z = float(camera_pose.qz)
            pose_msg.pose.orientation.w = float(camera_pose.qw)
            self.pose_pub.publish(pose_msg)

            t = TransformStamped()
            t.header = Header(stamp=now, frame_id=self.parent_frame_id)
            t.child_frame_id = self.frame_id
            t.transform.translation.x = float(camera_pose.tx)
            t.transform.translation.y = float(camera_pose.ty)
            t.transform.translation.z = float(camera_pose.tz)
            t.transform.rotation.x = float(camera_pose.qx)
            t.transform.rotation.y = float(camera_pose.qy)
            t.transform.rotation.z = float(camera_pose.qz)
            t.transform.rotation.w = float(camera_pose.qw)
            self.tf_broadcaster.sendTransform(t)

            if self.frame_count % 100 == 0:
                self.get_logger().info(f'Frames: {self.frame_count}, points: {n_points}')


def main(args=None):
    rclpy.init(args=args)
    node = Record3DPointCloud()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.running = False
        if node.session:
            node.session.disconnect()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
