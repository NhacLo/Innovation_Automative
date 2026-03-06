#!/usr/bin/env python3
"""
Simple Socket-based Gender Detection Sender
Sends gender data from Windows to WSL via TCP socket
No ROS Bridge required - simpler setup!
"""

import cv2
import time
import numpy as np
from collections import deque, Counter
import socket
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

# Socket Configuration
WSL_HOST = "localhost"  # Or use WSL IP from 'hostname -I'
WSL_PORT = 5555

# Model paths
FACE_PROTO = "deploy.prototxt"
FACE_MODEL = "res10_300x300_ssd_iter_140000_fp16.caffemodel"
GENDER_PROTO = "gender_deploy.prototxt"
GENDER_MODEL = "gender_net.caffemodel"


def send_to_wsl(sock, gender, total_people):
    """Send gender data to WSL via socket"""
    try:
        data = {
            "gender": gender,
            "total_people": total_people,
            "timestamp": time.time()
        }
        message = json.dumps(data) + "\n"
        sock.sendall(message.encode('utf-8'))
        return True
    except Exception as e:
        print(f"⚠️ Failed to send: {e}")
        return False


def main():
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
    
    # Connect to WSL
    print(f"🔗 Connecting to WSL at {WSL_HOST}:{WSL_PORT}...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((WSL_HOST, WSL_PORT))
        print("✅ Connected to WSL!")
    except Exception as e:
        print(f"❌ Failed to connect to WSL: {e}")
        print("💡 Make sure the receiver is running on WSL first!")
        cap.release()
        return
    
    # Buffer for smoothing
    gender_buffer = deque(maxlen=FILTER_WINDOW)
    
    print("💡 Press 'q' to quit.")
    print("🚀 Starting detection...")
    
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
            
            # Send to WSL when buffer is ready
            if len(gender_buffer) >= FILTER_WINDOW:
                success = send_to_wsl(sock, gender_label, total_people)
                if success:
                    print(f"📡 Sent to WSL -> Gender: {gender_label} | People: {total_people}")
            
            # Display info
            info_text = f"Gender: {gender_label} | Total: {total_people} | Buffer: {len(gender_buffer)}/{FILTER_WINDOW}"
            cv2.putText(frame, info_text, (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.imshow("Gender Detection -> WSL", frame)
            
            # Keyboard control
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("👋 Exiting...")
                break
            
            time.sleep(0.1)
    
    finally:
        sock.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
