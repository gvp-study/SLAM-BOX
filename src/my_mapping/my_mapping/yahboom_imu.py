import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Imu
from std_msgs.msg import Header
# Ensure you aren't missing 'builtin_interfaces'
import serial
import math

class YahboomIMUNode(Node):
    def __init__(self):
        super().__init__('yahboom_imu_node')
        # Create the publisher for standard IMU messages
        self.publisher_ = self.create_publisher(Imu, '/imu_raw_stream', 10)
        
        self.port = '/dev/ttyUSB1'
        self.baud = 9600
        
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=1)
            self.get_logger().info(f"🚀 Custom Yahboom Driver locked onto {self.port} at {self.baud} baud!")
        except Exception as e:
            self.get_logger().error(f"Failed to open port: {e}")
            return

        # Poll the serial port continuously
        self.timer = self.create_timer(0.005, self.read_serial)

    def euler_to_quaternion(self, roll, pitch, yaw):
        # ROS 2 requires radians, not degrees
        r = math.radians(roll)
        p = math.radians(pitch)
        y = math.radians(yaw)
        
        # Standard Euler to Quaternion conversion
        qx = math.sin(r/2) * math.cos(p/2) * math.cos(y/2) - math.cos(r/2) * math.sin(p/2) * math.sin(y/2)
        qy = math.cos(r/2) * math.sin(p/2) * math.cos(y/2) + math.sin(r/2) * math.cos(p/2) * math.sin(y/2)
        qz = math.cos(r/2) * math.cos(p/2) * math.sin(y/2) - math.sin(r/2) * math.sin(p/2) * math.cos(y/2)
        qw = math.cos(r/2) * math.cos(p/2) * math.cos(y/2) + math.sin(r/2) * math.sin(p/2) * math.sin(y/2)
        return qx, qy, qz, qw

    def read_serial(self):
        # Read everything currently in the buffer
        while self.ser.in_waiting > 0:
            if self.ser.read(1) == b'\x55':  # Header
                packet_type = self.ser.read(1)
                if packet_type == b'\x53':   # Angle Packet
                    data = self.ser.read(9)
                    if len(data) == 9:
                        roll_int = int.from_bytes(data[0:2], byteorder='little', signed=True)
                        pitch_int = int.from_bytes(data[2:4], byteorder='little', signed=True)
                        yaw_int = int.from_bytes(data[4:6], byteorder='little', signed=True)
                        
                        roll = (roll_int / 32768.0) * 180.0
                        pitch = (pitch_int / 32768.0) * 180.0
                        yaw = (yaw_int / 32768.0) * 180.0
                        
                        qx, qy, qz, qw = self.euler_to_quaternion(roll, pitch, yaw)
                        
                        msg = Imu()
                        msg.header.stamp = self.get_clock().now().to_msg()
                        msg.header.frame_id = 'imu_link'
                        msg.orientation.x = qx
                        msg.orientation.y = qy
                        msg.orientation.z = qz
                        msg.orientation.w = qw
                        # Spoof gravity so RViz shows the arrow
                        msg.linear_acceleration.z = 9.81
                        
                        self.publisher_.publish(msg)
                        # Optional: uncomment to debug in terminal
                        # self.get_logger().info(f"Published Yaw: {yaw:.2f}")



def main(args=None):
    rclpy.init(args=args)
    node = YahboomIMUNode()
    rclpy.spin(node)
    node.ser.close()
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()

    
