#!/usr/bin/env python3
"""
Record3D → ROS2 Bridge (threaded, no cv_bridge)
Streams iPhone RGBD + camera pose into ROS2 topics.
"""

import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
from geometry_msgs.msg import PoseStamped, TransformStamped
from std_msgs.msg import Header
from tf2_ros import TransformBroadcaster
from record3d import Record3DStream
from threading import Thread, Event
import time


class Record3DBridge(Node):
    def __init__(self):
        super().__init__('record3d_bridge')

        self.declare_parameter('device_index', 0)
        self.declare_parameter('frame_id', 'camera_link')
        self.declare_parameter('parent_frame_id', 'map')

        self.dev_idx = self.get_parameter('device_index').value
        self.frame_id = self.get_parameter('frame_id').value
        self.parent_frame_id = self.get_parameter('parent_frame_id').value

        # Publishers
        self.rgb_pub = self.create_publisher(Image, '/camera/color/image_raw', 10)
        self.depth_pub = self.create_publisher(Image, '/camera/depth/image_raw', 10)
        self.rgb_info_pub = self.create_publisher(CameraInfo, '/camera/color/camera_info', 10)
        self.depth_info_pub = self.create_publisher(CameraInfo, '/camera/depth/camera_info', 10)
        self.pose_pub = self.create_publisher(PoseStamped, '/camera/pose', 10)
        self.tf_broadcaster = TransformBroadcaster(self)

        # Record3D
        self.event = Event()
        self.session = None
        self.frame_count = 0
        self.running = True

        self.connect_to_device()

        # Spin up a dedicated thread for frame processing
        self.frame_thread = Thread(target=self.frame_loop, daemon=True)
        self.frame_thread.start()

        self.get_logger().info('Record3D ROS2 bridge started!')

    def connect_to_device(self):
        self.get_logger().info('Searching for Record3D devices...')
        devs = Record3DStream.get_connected_devices()
        self.get_logger().info(f'{len(devs)} device(s) found')

        if len(devs) <= self.dev_idx:
            raise RuntimeError('No Record3D device found. Is the app streaming?')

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
        self.get_logger().warn('Record3D stream stopped!')
        self.running = False

    def frame_loop(self):
        """Dedicated thread: wait for frames and publish immediately."""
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
            header = Header(stamp=now, frame_id=self.frame_id)

            # RGB — direct bytes
            rgb_msg = Image()
            rgb_msg.header = header
            rgb_msg.height, rgb_msg.width = rgb.shape[:2]
            rgb_msg.encoding = 'rgb8'
            rgb_msg.is_bigendian = False
            rgb_msg.step = rgb_msg.width * 3
            rgb_msg.data = bytes(rgb)
            self.rgb_pub.publish(rgb_msg)

            # Depth — float32
            depth_msg = Image()
            depth_msg.header = header
            depth_msg.height, depth_msg.width = depth.shape[:2]
            depth_msg.encoding = '32FC1'
            depth_msg.is_bigendian = False
            depth_msg.step = depth_msg.width * 4
            depth_msg.data = bytes(depth)
            self.depth_pub.publish(depth_msg)

            # Camera Info
            rgb_h, rgb_w = rgb.shape[:2]
            depth_h, depth_w = depth.shape[:2]
            self.rgb_info_pub.publish(self.make_camera_info(intrinsics, rgb_w, rgb_h, now))
            self.depth_info_pub.publish(self.make_camera_info(intrinsics, depth_w, depth_h, now))

            # Pose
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

            # TF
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
                self.get_logger().info(f'Frames: {self.frame_count}')

    def make_camera_info(self, coeffs, width, height, stamp):
        msg = CameraInfo()
        msg.header = Header(stamp=stamp, frame_id=self.frame_id)
        msg.width = width
        msg.height = height
        msg.distortion_model = 'plumb_bob'
        msg.d = [0.0, 0.0, 0.0, 0.0, 0.0]
        fx, fy = float(coeffs.fx), float(coeffs.fy)
        cx, cy = float(coeffs.tx), float(coeffs.ty)
        msg.k = [fx, 0.0, cx, 0.0, fy, cy, 0.0, 0.0, 1.0]
        msg.r = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
        msg.p = [fx, 0.0, cx, 0.0, 0.0, fy, cy, 0.0, 0.0, 0.0, 1.0, 0.0]
        return msg


def main(args=None):
    rclpy.init(args=args)
    node = Record3DBridge()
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
