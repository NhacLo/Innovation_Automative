#!/usr/bin/env python3
import cv2
import time
import numpy as np
from collections import deque, Counter

# ==========================
# 📦 CONSTANTS
# ==========================
CONF_THRESHOLD = 0.6   # Confidence threshold for face detection
BRIGHTNESS_ALPHA = 1.3 # Brightness gain
BRIGHTNESS_BETA = 15   # Brightness offset
GAUSSIAN_BLUR = (3, 3) # Slight smoothing
GENDER_LIST = ["Male", "Female"]
FILTER_WINDOW = 50     # Number of detections for smoothing filter

FACE_PROTO = "deploy.prototxt"
FACE_MODEL = "res10_300x300_ssd_iter_140000_fp16.caffemodel"
GENDER_PROTO = "gender_deploy.prototxt"
GENDER_MODEL = "gender_net.caffemodel"


def detect_gender_and_count():
    """
    Detects gender and counts people from camera feed.
    
    Returns:
        dict: {
            'gender': str (Male/Female/Unknown),
            'total_people': int,
            'buffer_ready': bool (True if enough samples collected)
        }
    """
    # Load models
    print("⏳ Loading models...")
    face_net = cv2.dnn.readNetFromCaffe(FACE_PROTO, FACE_MODEL)
    gender_net = cv2.dnn.readNetFromCaffe(GENDER_PROTO, GENDER_MODEL)
    print("✅ Models loaded successfully.")
    
    # Initialize camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Error: Could not open camera.")
        return {'gender': 'Error', 'total_people': 0, 'buffer_ready': False}
    
    # Buffer for smoothing
    gender_buffer = deque(maxlen=FILTER_WINDOW)
    
    print("💡 Press 'q' to quit and return result.")
    
    gender_label = "Unknown"
    total_people = 0
    is_running = False
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("⚠️ Frame capture failed.")
                break
            
            # Enhance frame for low light
            frame = cv2.convertScaleAbs(frame, alpha=BRIGHTNESS_ALPHA, beta=BRIGHTNESS_BETA)
            frame = cv2.GaussianBlur(frame, GAUSSIAN_BLUR, 0)
            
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
                    
                    # Smoothed gender prediction
                    most_common = Counter(gender_buffer).most_common(1)
                    gender_label = most_common[0][0] if most_common else gender
                    
                    color = (255, 0, 0) if gender_label == "Male" else (255, 0, 255)
                    cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                    cv2.putText(frame, gender_label, (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            
            # Display results on terminal
            if is_running and len(gender_buffer) >= FILTER_WINDOW:
                print(f"Detection -> Gender: {gender_label} | Total People: {total_people}")
            
            # Display info
            info_text = f"Gender: {gender_label} | Total: {total_people} | Samples: {len(gender_buffer)}/{FILTER_WINDOW}"
            cv2.putText(frame, info_text, (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.imshow("Gender & People Counter", frame)
            
            # Keyboard control
            key = cv2.waitKey(1) & 0xFF
            if key == ord('1'):
                is_running = True
                print("Đã bắt đầu trả kết quả.")
            elif key == ord('0'):
                is_running = False
                print("Đã dừng trả kết quả.")
            elif key == ord('q'):
                print("Returning result...")
                break
    
    finally:
        # Cleanup
        cap.release()
        cv2.destroyAllWindows()
    
    # Return final result
    return {
        'gender': gender_label,
        'total_people': total_people,
        'buffer_ready': len(gender_buffer) >= FILTER_WINDOW
    }


# Example usage
if __name__ == "__main__":
    result = detect_gender_and_count()
    print("📊 FINAL RESULT:")
    print(f"   Gender: {result['gender']}")
    print(f"   Total People: {result['total_people']}")
    print(f"   Buffer Ready: {result['buffer_ready']}")