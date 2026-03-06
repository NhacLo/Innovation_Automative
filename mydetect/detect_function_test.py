import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import json
import time
from detect_func import detect_gender_and_count 

class GenderDetectionPublisher(Node):
    def __init__(self):
        super().__init__('gender_detection_publisher')
        # Tạo topic trùng tên với bên Ubuntu đang lắng nghe
        self.publisher_ = self.create_publisher(String, '/gender_detection', 10)
        self.get_logger().info("ROS2 Node đã khởi tạo (Male=ON, Female=OFF)")

    def prepare_and_publish(self, detection_result):
        gender = detection_result.get('gender', 'Unknown')
        
        if gender == "Male":
            label = "ON"
        elif gender == "Female":
            label = "OFF"
        else:
            label = "UNKNOWN"

        payload = {'label': label}
        
        msg = String()
        msg.data = json.dumps(payload)
        self.publisher_.publish(msg)
        
        self.get_logger().info(f'Published: {payload}')

def main(args=None):
    rclpy.init(args=args)
    node = GenderDetectionPublisher()

    try:
        while rclpy.ok():
            # Gọi hàm xử lý ảnh
            detection_result = detect_gender_and_count()
            
            # Gửi dữ liệu qua ROS2
            node.prepare_and_publish(detection_result)
            
            # Nghỉ 1 giây hoặc tùy chỉnh theo tốc độ xử lý
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("Đang dừng chương trình...")
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()