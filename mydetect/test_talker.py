import time
import json
import roslibpy

# Thông số kết nối - HÃY KIỂM TRA IP CỦA BẠN BẰNG LỆNH 'hostname -I' TRÊN WSL
WSL_IP = '172.27.237.191'  # Thay bằng IP thực tế của Ubuntu
PORT = 9090

def test_talker():
    client = roslibpy.Ros(host=WSL_IP, port=PORT)
    # Khai báo topic thử nghiệm
    topic = roslibpy.Topic(client, '/test_connection', 'std_msgs/String')

    try:
        client.run()
        print(f"Đang kết nối tới {WSL_IP}:{PORT}...")
        
        counter = 0
        while client.is_connected:
            message_data = {
                'count': counter,
                'status': 'Windows is talking!',
                'timestamp': time.ctime()
            }
            
            # Gửi dữ liệu
            topic.publish(roslibpy.Message({'data': json.dumps(message_data)}))
            
            print(f"Đã gửi: {counter}")
            counter += 1
            time.sleep(1) # Gửi mỗi giây 1 lần

    except KeyboardInterrupt:
        print("Dừng chương trình.")
    except Exception as e:
        print(f"Lỗi: {e}")
    finally:
        topic.unadvertise()
        client.terminate()

if __name__ == "__main__":
    test_talker()