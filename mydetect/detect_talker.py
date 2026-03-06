#!/usr/bin/env python3
import time
import json
import cv2
import roslibpy
from detect_func import detect_gender_and_count
WSL_IP = '172.27.237.191' 
PORT = 9090


# processing data
def prepare_data(detection_result):
    gender = detection_result.get('gender', 'Unknown')
    total_people = detection_result.get('total_people', 0)

    if gender == "Male":
        label = "ON"
    elif gender == "Female":
        label = "OFF"
    else:
        label = "UNKNOWN"

    return {
        'label': label,
        #'gender': gender,
        #'total_people': total_people,
        #'timestamp': time.time()
    }


def main():
    print("Starting roslibpy talker (Male=ON, Female=OFF)…")

    # Connect to rosbridge on WSL
    client = roslibpy.Ros(host=WSL_IP, port=PORT)
    topic = roslibpy.Topic(client, '/gender_detection', 'std_msgs/String')
    try:
        client.run()  # start websocket connection
        if not client.is_connected:
            print("Could not connect to rosbridge. Is it running on WSL?")
            return
        # Run detection once (press 'q' in the camera window to finish)
        
        while client.is_connected:
        # Publish JSON string on ROS topic
                detection_result = detect_gender_and_count()
                payload = prepare_data(detection_result)
                message = roslibpy.Message({'data': json.dumps(payload)})
                topic.publish(message)

                print("Published to ROS topic:")
                print(f"   Topic: /gender_detection")
                print(f"   Payload: {payload}")
                time.sleep(1)
    except KeyboardInterrupt:
        print("Dừng chương trình.")
    except Exception as e:
        print(f"Lỗi: {e}")
    finally:
        topic.unadvertise()
        client.terminate()

if __name__ == "__main__":
    main()