import cv2
import sys

# --- PHẦN FIX LỖI CHO PYTHON 3.12 ---
try:
    import mediapipe as mp
except ImportError:
    print("Vẫn chưa cài được thư viện. Hãy chạy lệnh cài đặt ở Bước 1.")
    sys.exit()

# Trên Python 3.12, cách gọi mp.solutions bị lỗi, phải gọi trực tiếp thế này:
try:
    from mediapipe.python.solutions import hands as mp_hands
    from mediapipe.python.solutions import drawing_utils as mp_drawing
except ImportError:
    # Fallback cho các phiên bản python cũ hơn nếu cần
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

# --- CẤU HÌNH ---
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7
)

last_command = ""

def detect_gesture(landmarks):
    # Lấy tọa độ
    index_tip = landmarks[8]
    index_pip = landmarks[6]
    index_mcp = landmarks[5]
    
    middle_tip = landmarks[12]; middle_pip = landmarks[10]
    ring_tip   = landmarks[16]; ring_pip   = landmarks[14]
    pinky_tip  = landmarks[20]; pinky_pip  = landmarks[18]

    # Kiểm tra các ngón con có gập không (Y tip > Y pip)
    fingers_folded = (
        middle_tip.y > middle_pip.y and
        ring_tip.y > ring_pip.y and
        pinky_tip.y > pinky_pip.y
    )

    # Kiểm tra ngón trỏ
    index_folded = index_tip.y > index_pip.y

    # 1. NẮM TAY (B_ON)
    if fingers_folded and index_folded:
        return "B_ON"

    # 2. CHỈ TAY (Ngón trỏ duỗi, còn lại gập)
    if fingers_folded and not index_folded:
        dx = index_tip.x - index_mcp.x
        dy = index_tip.y - index_mcp.y

        if abs(dx) > abs(dy): 
            # Đi ngang (Lưu ý: Ảnh đã lật nên logic đảo ngược)
            return "R_ON" if dx > 0 else "L_ON"
        else:
            # Đi dọc
            if dy < 0: return "T_ON"
            
    return "STOP"

# --- MAIN LOOP ---
cap = cv2.VideoCapture(0)
print("Đã khởi động Camera...")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break

    # Lật ảnh
    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    results = hands.process(rgb_frame)
    current_cmd = "STOP"

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            current_cmd = detect_gesture(hand_landmarks.landmark)

    # In ra Terminal
    if current_cmd != last_command:
        if current_cmd != "STOP":
            print(f"GỬI: {current_cmd}")
        last_command = current_cmd

    # Hiển thị
    cv2.putText(frame, f"CMD: {current_cmd}", (10, 60), 
                cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 255, 0), 3)
    
    cv2.imshow('Python 3.12 Fix', frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()