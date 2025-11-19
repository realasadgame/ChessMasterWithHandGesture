import cv2
import mediapipe as mp
import pyautogui
import math
import numpy as np

# --- Configuration ---
SCREEN_WIDTH, SCREEN_HEIGHT = pyautogui.size()
CAMERA_WIDTH, CAMERA_HEIGHT = 640, 480
PINCH_THRESHOLD = 0.05
SMOOTHING = 0.7

# --- Initialization ---
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

cap = cv2.VideoCapture(0)
cap.set(3, CAMERA_WIDTH)
cap.set(4, CAMERA_HEIGHT)

mouse_button_down = False
prev_mouse_x, prev_mouse_y = pyautogui.position()

print("Gesture Controller is running...")
print("Show an open palm to move the cursor.")
print("Pinch to click and drag. Press 'q' to quit.")

# --- Main Loop ---
try:
    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            continue

        frame = cv2.flip(frame, 1)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_frame)

        if results.multi_hand_landmarks:
            hand_landmarks = results.multi_hand_landmarks

            # --- Get Key Landmark Positions ---
            index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
            thumb_tip = hand_landmarks.landmark[mp_hands.HandLandmark.THUMB_TIP]
            palm_center = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_MCP]  # Base of middle finger

            # Get landmarks to check for open hand
            index_pip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_PIP]
            middle_pip = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_PIP]
            ring_pip = hand_landmarks.landmark[mp_hands.HandLandmark.RING_FINGER_PIP]
            pinky_pip = hand_landmarks.landmark[mp_hands.HandLandmark.PINKY_PIP]
            pinky_tip = hand_landmarks.landmark[mp_hands.HandLandmark.PINKY_TIP]

            # --- Gesture Detection ---
            # 1. Check for Pinch
            pinch_distance = math.hypot(thumb_tip.x - index_tip.x, thumb_tip.y - index_tip.y)
            is_pinching = pinch_distance < PINCH_THRESHOLD

            # 2. Check for Open Hand
            is_hand_open = (index_tip.y < index_pip.y and
                            middle_pip.y > hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_TIP].y and
                            ring_pip.y > hand_landmarks.landmark[mp_hands.HandLandmark.RING_FINGER_TIP].y and
                            pinky_pip.y > pinky_tip.y)

            # --- Control Logic ---
            # 1. Handle Clicking
            if is_pinching and not mouse_button_down:
                pyautogui.mouseDown(button='left')
                mouse_button_down = True
                print("Pinch Detected: Mouse Down")

            if not is_pinching and mouse_button_down:
                pyautogui.mouseUp(button='left')
                mouse_button_down = False
                print("Pinch Released: Mouse Up")

            # 2. Handle Cursor Movement
            control_point = None
            if mouse_button_down:  # If dragging, use precise fingertip control
                control_point = index_tip
                cv2.circle(frame, (int(control_point.x * CAMERA_WIDTH), int(control_point.y * CAMERA_HEIGHT)), 10,
                           (0, 0, 255), -1)
            elif is_hand_open:  # If just moving, use the stable palm center
                control_point = palm_center
                cv2.circle(frame, (int(control_point.x * CAMERA_WIDTH), int(control_point.y * CAMERA_HEIGHT)), 10,
                           (0, 255, 0), -1)

            if control_point:
                target_mouse_x = np.interp(control_point.x, [0.1, 0.9], [0, SCREEN_WIDTH])
                target_mouse_y = np.interp(control_point.y, [0.1, 0.9], [0, SCREEN_HEIGHT])

                current_mouse_x = prev_mouse_x + (target_mouse_x - prev_mouse_x) * SMOOTHING
                current_mouse_y = prev_mouse_y + (target_mouse_y - prev_mouse_y) * SMOOTHING

                pyautogui.moveTo(current_mouse_x, current_mouse_y)
                prev_mouse_x, prev_mouse_y = current_mouse_x, current_mouse_y

        cv2.imshow('Gesture Controller', frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
finally:
    cap.release()
    cv2.destroyAllWindows()
    print("Gesture Controller stopped.")