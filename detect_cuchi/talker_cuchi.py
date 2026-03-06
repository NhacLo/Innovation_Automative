WRIST  = 0

THUMB_CMC = 1
THUMB_MCP = 2
THUMB_IP  = 3
THUMB_TIP = 4

INDEX_FINGER_MCP = 5
INDEX_FINGER_PIP = 6
INDEX_FINGER_DIP = 7
INDEX_FINGER_TIP = 8

MIDDLE_FINGER_MCP = 9
MIDDLE_FINGER_PIP = 10
MIDDLE_FINGER_DIP = 11
MIDDLE_FINGER_TIP = 12

RING_FINGER_MCP = 13
RING_FINGER_PIP = 14   
RING_FINGER_DIP = 15
RING_FINGER_TIP = 16

PINKY_MCP = 17
PINKY_PIP = 18
PINKY_DIP = 19
PINKY_TIP = 20


from platform import node
import time
import cv2
import mediapipe as mp  
import math
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
import json

class DetectPulictoROS(Node):
    def __init__(self):
        super().__init__('hand_gesture_recognizer')
        self.publisher_ = self.create_publisher(String, '/hand_gesture', 10)
        self.get_logger().info("Hand Gesture Recognizer Node has been started.")
    def publish_gesture(self, gesture):
        msg = String()
        data = {'label': gesture}
        msg.data = json.dumps(data) 
        self.publisher_.publish(msg)
        self.get_logger().info(f'Published gesture JSON: {msg.data}')
        
mp_drawring = mp.solutions.drawing_utils
mp_hands = mp.solutions.hands
mp_drawing_styles = mp.solutions.drawing_styles

def calculate_distance(point1, point2):
    return math.sqrt((point1.x - point2.x) ** 2 + (point1.y - point2.y) ** 2 + (point1.z - point2.z) ** 2)
def is_finger_extended(hand_landmarks, finger_tip, finger_dip,finger_mcp,wrist):
    tip = hand_landmarks.landmark[finger_tip]
    dip = hand_landmarks.landmark[finger_dip]
    mcp = hand_landmarks.landmark[finger_dip - 2]  # MCP is two indices before TIP
    return tip.y < dip.y and dip.y < mcp.y 
def count_extended_fingers(hand_landmarks, handedness):
    thumb_tip = hand_landmarks.landmark[THUMB_TIP]
    thumb_ip = hand_landmarks.landmark[THUMB_IP]
    thumb_mcp = hand_landmarks.landmark[THUMB_MCP]
    if handedness == "Right":
        return thumb_tip.x > thumb_ip.x
    else:
        return thumb_tip.x < thumb_ip.x
def detect_gesture(hand_landmarks, handedness):
    fingers_extended = []
    fingers_extended.append(count_extended_fingers(hand_landmarks, handedness))  # Thumb
    fingers_extended.append(is_finger_extended(hand_landmarks, mp_hands.HandLandmark.INDEX_FINGER_TIP, 
                                                  mp_hands.HandLandmark.INDEX_FINGER_DIP,
                                                  mp_hands.HandLandmark.INDEX_FINGER_MCP,
                                                  mp_hands.HandLandmark.WRIST))  # Index
    fingers_extended.append(is_finger_extended(hand_landmarks, mp_hands.HandLandmark.MIDDLE_FINGER_TIP,
                                                  mp_hands.HandLandmark.MIDDLE_FINGER_DIP,
                                                  mp_hands.HandLandmark.MIDDLE_FINGER_MCP,
                                                  mp_hands.HandLandmark.WRIST))  # Middle
    fingers_extended.append(is_finger_extended(hand_landmarks, mp_hands.HandLandmark.RING_FINGER_TIP,
                                                  mp_hands.HandLandmark.RING_FINGER_DIP,
                                                  mp_hands.HandLandmark.RING_FINGER_MCP,
                                                  mp_hands.HandLandmark.WRIST))  # Ring
    fingers_extended.append(is_finger_extended(hand_landmarks, mp_hands.HandLandmark.PINKY_TIP,
                                                 mp_hands.HandLandmark.PINKY_DIP, 
                                                 mp_hands.HandLandmark.PINKY_MCP,
                                                 mp_hands.HandLandmark.WRIST))  # Pinky
    num_extended = sum(fingers_extended)
    if (num_extended == 0):
        print("BRAKE_ON")
        return "BRAKE_ON"
    if fingers_extended == [False, True, False, False, False]:
        #check 
        index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
        wrist = hand_landmarks.landmark[mp_hands.HandLandmark.WRIST]

        dx = index_tip.x - wrist.x
        dy = index_tip.y - wrist.y
        if dy < -0.3: 
            print("GO_AHEAD")
            return "GO_AHEAD"
        if dy > 0.3:  
            print("GO_BACK")
            return "GO_BACK"
    if fingers_extended == [False, True, True, False, False]:
        #check 
        index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
        wrist = hand_landmarks.landmark[mp_hands.HandLandmark.WRIST]
        if handedness == "Left":
            print("LEFT")
            return "LEFT"
        elif handedness == "Right":
            print("RIGHT")
            return "RIGHT"
    return "UNKNOWN"
    # Flip the image horizontally for a later selfie-view display, and convert


# --- ROS2 Node Initialization ---
rclpy.init()
node = DetectPulictoROS()

cap = cv2.VideoCapture(0)
with mp_hands.Hands(
        model_complexity = 0,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7,
        max_num_hands=2) as hands:
    while cap.isOpened():
        success, image = cap.read()
        if not success:
            print("Ignoring empty camera frame.")
            continue
        image.flags.writeable = False
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = hands.process(image)

        image.flags.writeable = True
        image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

        if results.multi_hand_landmarks and results.multi_handedness:
            for hand_landmarks, handedness in zip(results.multi_hand_landmarks, 
                                                  results.multi_handedness):
                mp_drawring.draw_landmarks(
                    image,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing_styles.get_default_hand_landmarks_style(),
                    mp_drawing_styles.get_default_hand_connections_style()
                )
                hand_label = handedness.classification[0].label
                gesture = detect_gesture(hand_landmarks, hand_label)
                node.publish_gesture(gesture)
                h,w,c = image.shape
                writs = hand_landmarks.landmark[mp_hands.HandLandmark.WRIST]
                cx, cy = int(writs.x * w), int(writs.y * h)

                cv2.putText(image, gesture, (cx - 50, cy - 30),cv2.FONT_HERSHEY_SIMPLEX,1, (255, 0, 0), 2)
                cv2.putText(image, f'{hand_label}', (cx - 50, cy - 60),cv2.FONT_HERSHEY_SIMPLEX,1, (0, 255, 0), 2)
        
        cv2.imshow('Hand Gesture Recognition', cv2.flip(image, 1))
        if cv2.waitKey(5) & 0xFF == 27:
            break
cap.release()
cv2.destroyAllWindows()
rclpy.shutdown()