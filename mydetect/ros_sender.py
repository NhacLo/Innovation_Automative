#!/usr/bin/env python3
"""
ROS Gender Detection Publisher for Windows -> WSL
This program detects gender using OpenCV on Windows and publishes to ROS on WSL
"""

import cv2
import time
import numpy as np
from collections import deque, Counter
import requests
import json

# ==========================
# 📦 CONFIGURATION
# ==========================
CONF_THRESHOLD = 0.6
BRIGHTNESS_ALPHA = 1.3
BRIGHTNESS_BETA = 15
GAUSSIAN_BLUR = (3, 3)
GENDER_LIST = ["Male", "Female"]
FILTER_WINDOW = 50

# ROS Bridge Configuration (HTTP REST API)
WSL_IP = "localhost"  # Change to WSL IP if needed (run 'hostname -I' in WSL)
ROS_BRIDGE_PORT = 9090
ROS_TOPIC = "/gender_detection"

# Model paths
FACE_PROTO = "deploy.prototxt"
FACE_MODEL = "res10_300x300_ssd_iter_140000_fp16.caffemodel"
GENDER_PROTO = "gender_deploy.prototxt"
GENDER_MODEL = "gender_net.caffemodel"


class ROSPublisher:
    """Simple ROS publisher using rosbridge HTTP"""
    
    def __init__(self, wsl_ip, port, topic):
        self.base_url = f"http://{wsl_ip}:{port}"
        self.topic = topic
        print(f"🔗 Connecting to ROS Bridge at {self.base_url}")
    
    def publish(self, gender, total_people, confidence=1.0):
        """Publish gender detection data to ROS topic"""
        message = {
            "op": "publish",
            "topic": self.topic,
            "msg": {
                "gender": gender,
                "total_people": total_people,
                "confidence": confidence,
                "timestamp": time.time()
            }
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/publish",
                json=message,
                timeout=1
            )
            return response.status_code == 200
        except Exception as e:
            print(f"⚠️ Failed to publish: {e}")
            return False


def detect_and_publish_to_ros():
    """Main function to detect gender and publish to ROS"""
    
    # Load models
    print("⏳ Loading models...")
    face_net = cv2.dnn.readNetFromCaffe(FACE_PROTO, FACE_MODEL)
    gender_net = cv2.dnn.readNetFromCaffe(GENDER_PROTO, GENDER_MODEL)
    print("✅ Models loaded successfully.")
    
    # Initialize camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Error: Could not open camera.")
        return
    
    # Initialize ROS publisher
    ros_pub = ROSPublisher(WSL_IP, ROS_BRIDGE_PORT, ROS_TOPIC)
    
    # Buffer for smoothing
    gender_buffer = deque(maxlen=FILTER_WINDOW)
    
    print("💡 Press 'q' to quit.")
    print("🚀 Starting detection and ROS publishing...")
    
    door_switch = 1  # Always active
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("⚠️ Frame capture failed.")
                break
            
            # Enhance frame
            frame = cv2.convertScaleAbs(frame, alpha=BRIGHTNESS_ALPHA, beta=BRIGHTNESS_BETA)
            frame = cv2.GaussianBlur(frame, GAUSSIAN_BLUR, 0)
            
            gender_label = "Unknown"
            total_people = 0
            
            # Face detection
            h, w = frame.shape[:2]
            blob = cv2.dnn.blobFromImage(frame, 1.0, (300, 300),
                                         (104.0, 177.0, 123.0), False, False)
            face_net.setInput(blob)
            detections = face_net.forward()
            
            faces = []
            for i in range(detections.shape[2]):
                confidence = detections[0, 0, i, 2]
                if confidence > CONF_THRESHOLD:
                    box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
                    (x1, y1, x2, y2) = box.astype(int)
                    faces.append((x1, y1, x2, y2))
            
            total_people = len(faces)
            
            # Gender recognition for rightmost face
            if faces:
                rightmost_face = max(faces, key=lambda b: b[2])
                (x1, y1, x2, y2) = rightmost_face
                face_img = frame[y1:y2, x1:x2]
                
                if face_img.size > 0:
                    blob = cv2.dnn.blobFromImage(
                        face_img, 1.0, (227, 227),
                        (78.4263377603, 87.7689143744, 114.895847746),
                        swapRB=False
                    )
                    gender_net.setInput(blob)
                    gender_preds = gender_net.forward()
                    gender = GENDER_LIST[gender_preds[0].argmax()]
                    
                    gender_buffer.append(gender)
                    
                    # Smoothed prediction
                    most_common = Counter(gender_buffer).most_common(1)
                    gender_label = most_common[0][0] if most_common else gender
                    
                    color = (255, 0, 0) if gender_label == "Male" else (255, 0, 255)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(frame, gender_label, (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            
            # Publish to ROS when buffer is ready
            if len(gender_buffer) >= FILTER_WINDOW:
                success = ros_pub.publish(gender_label, total_people)
                if success:
                    print(f"📡 Published to ROS -> Gender: {gender_label} | People: {total_people}")
            
            # Display info
            info_text = f"Gender: {gender_label} | Total: {total_people} | Buffer: {len(gender_buffer)}/{FILTER_WINDOW}"
            cv2.putText(frame, info_text, (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.imshow("Gender Detection -> ROS", frame)
            
            # Keyboard control
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("👋 Exiting...")
                break
            
            time.sleep(0.1)
    
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    detect_and_publish_to_ros()
