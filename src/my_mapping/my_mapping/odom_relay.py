import rclpy, math
from rclpy.node import Node
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Imu

def quat_multiply(q1, q2):
    """Multiply two quaternions (x,y,z,w)"""
    x1, y1, z1, w1 = q1
    x2, y2, z2, w2 = q2
    return (
        w1*x2 + x1*w2 + y1*z2 - z1*y2,
        w1*y2 - x1*z2 + y1*w2 + z1*x2,
        w1*z2 + x1*y2 - y1*x2 + z1*w2,
        w1*w2 - x1*x2 - y1*y2 - z1*z2
    )

class OdomRelay(Node):
    def __init__(self):
        super().__init__('odom_relay')
        
        # Rotate odom by -90 degrees to align TF with actual robot orientation
        yaw_offset = -math.pi / 2.0

        self.rot_quat = (0.0, 0.0, math.sin(yaw_offset/2), math.cos(yaw_offset/2))
        
        self.sub_raw = self.create_subscription(Odometry, '/chassis/odom', self.cb_raw, 10)

        self.pub_odom = self.create_publisher(Odometry, '/odom', 10)  # was /odom
        
        self.sub_imu = self.create_subscription(Imu, '/chassis/imu', self.cb_imu, 10)

        self.pub_imu = self.create_publisher(Imu, '/imu_fixed', 10)


    def cb_raw(self, msg):
        # Inject small non-zero covariances (sim sends 0.0 = infinite confidence)
        # 6x6 covariance matrix: [x, y, z, rot_x, rot_y, rot_z]
        msg.pose.covariance = [
            1e-5, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 1e-5, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 1e-5, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 1e-5, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 1e-5, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 1e-5
        ]
        msg.twist.covariance = [
            1e-5, 0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 1e-5, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 1e-5, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 1e-5, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 1e-5, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 1e-5
        ]
        self.pub_odom.publish(msg)

    def cb_imu(self, msg):
        # Rotate IMU orientation to match rotated odom frame
        q_orig = (msg.orientation.x, msg.orientation.y, msg.orientation.z, msg.orientation.w)
        q_new = quat_multiply(self.rot_quat, q_orig)
        msg.orientation.x = q_new[0]
        msg.orientation.y = q_new[1]
        msg.orientation.z = q_new[2]
        msg.orientation.w = q_new[3]
        
        # Fix covariances
        msg.orientation_covariance = [0.01 if i % 4 == 0 else 0.0 for i in range(9)]
        msg.angular_velocity_covariance = [0.01 if i % 4 == 0 else 0.0 for i in range(9)]
        msg.linear_acceleration_covariance = [0.01 if i % 4 == 0 else 0.0 for i in range(9)]
        self.pub_imu.publish(msg)

def main():
    rclpy.init()
    rclpy.spin(OdomRelay())

if __name__ == '__main__':
    main()


        
