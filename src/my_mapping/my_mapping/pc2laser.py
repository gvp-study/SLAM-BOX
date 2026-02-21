import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan

class ScanFrameFixer(Node):
    def __init__(self):
        super().__init__('pc2laser')
        # Subscribe with RELIABLE (Isaac Sim default)
        self.sub = self.create_subscription(
            LaserScan, '/scan_raw', self.cb, 10
        )
        # Publish with BEST_EFFORT (what SLAM expects)
        qos = rclpy.qos.QoSProfile(
            depth=10,
            reliability=rclpy.qos.ReliabilityPolicy.BEST_EFFORT
        )
        self.pub = self.create_publisher(LaserScan, '/scan', qos)

    def cb(self, msg):
        msg.header.frame_id = 'base_link'
        self.pub.publish(msg)

def main():
    rclpy.init()
    rclpy.spin(ScanFrameFixer())

if __name__ == '__main__':
    main()
