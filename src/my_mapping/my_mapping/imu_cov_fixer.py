#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu

class ImuCovFixer(Node):
    def __init__(self):
        super().__init__('imu_cov_fixer')

        self.declare_parameter('input_topic', '/imu_raw_stream')
        self.declare_parameter('output_topic', '/imu/data')

        # Reasonable starter covariances (tune later)
        self.declare_parameter('orientation_cov', 1.00)   # rad^2
        self.declare_parameter('angular_vel_cov', 0.02)   # (rad/s)^2
        self.declare_parameter('linear_acc_cov', 0.1)     # (m/s^2)^2

        in_topic = self.get_parameter('input_topic').value
        out_topic = self.get_parameter('output_topic').value

        self.sub = self.create_subscription(Imu, in_topic, self.cb, 50)
        self.pub = self.create_publisher(Imu, out_topic, 50)

        self.get_logger().info(f"Republishing IMU {in_topic} -> {out_topic} with non-zero covariances")

    def cb(self, msg: Imu):
        out = Imu()
        out.header = msg.header
        out.orientation = msg.orientation
        out.angular_velocity = msg.angular_velocity
        out.linear_acceleration = msg.linear_acceleration

        oc = float(self.get_parameter('orientation_cov').value)
        gc = float(self.get_parameter('angular_vel_cov').value)
        ac = float(self.get_parameter('linear_acc_cov').value)

        # Fill diagonal covariances
        out.orientation_covariance = [0.0]*9
        out.angular_velocity_covariance = [0.0]*9
        out.linear_acceleration_covariance = [0.0]*9

        out.orientation_covariance[0] = oc
        out.orientation_covariance[4] = oc
        out.orientation_covariance[8] = oc

        out.angular_velocity_covariance[0] = gc
        out.angular_velocity_covariance[4] = gc
        out.angular_velocity_covariance[8] = gc

        out.linear_acceleration_covariance[0] = ac
        out.linear_acceleration_covariance[4] = ac
        out.linear_acceleration_covariance[8] = ac

        self.pub.publish(out)

def main():
    rclpy.init()
    node = ImuCovFixer()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
