import cv2
import mediapipe as mp
import pyautogui

# --- Configuration ---
GAS_KEY = 'right'
BRAKE_KEY = 'left'

# --- Initialization ---
# Initialize MediaPipe Hands to detect one hand
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,  # Changed back to 1
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5
)
mp_drawing = mp.solutions.drawing_utils

# Initialize Webcam
cap = cv2.VideoCapture(0)

# Variables to keep track of which key is currently pressed down
gas_pressed = False
brake_pressed = False

print("Starting Gesture Control. Press 'q' in the camera window to quit.")

# --- Main Loop ---
while cap.isOpened():
    success, frame = cap.read()
    if not success:
        continue

    frame = cv2.flip(frame, 1)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)

    # --- Gesture Recognition Logic ---
    if results.multi_hand_landmarks:
        # Get the first (and only) detected hand
        hand_landmarks = results.multi_hand_landmarks[0]
        mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

        # Get landmarks for gesture detection
        index_tip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP]
        index_pip = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_PIP]
        middle_tip = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_TIP]
        middle_pip = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_PIP]
        ring_tip = hand_landmarks.landmark[mp_hands.HandLandmark.RING_FINGER_TIP]
        ring_pip = hand_landmarks.landmark[mp_hands.HandLandmark.RING_FINGER_PIP]
        pinky_tip = hand_landmarks.landmark[mp_hands.HandLandmark.PINKY_TIP]
        pinky_pip = hand_landmarks.landmark[mp_hands.HandLandmark.PINKY_PIP]

        # Gesture 1: Open Hand (Fingers are extended)
        is_hand_open = (index_tip.y < index_pip.y and
                        middle_tip.y < middle_pip.y and
                        ring_tip.y < ring_pip.y and
                        pinky_tip.y < pinky_pip.y)

        # Gesture 2: Closed Fist (Fingers are curled)
        is_fist = (index_tip.y > index_pip.y and
                   middle_tip.y > middle_pip.y and
                   ring_tip.y > ring_pip.y and
                   pinky_tip.y > pinky_pip.y)

        # --- Keyboard Control Logic ---
        if is_hand_open:
            print("Gesture: GAS (Open Hand)")
            if not gas_pressed:
                pyautogui.keyDown(GAS_KEY)
                gas_pressed = True
            if brake_pressed:
                pyautogui.keyUp(BRAKE_KEY)
                brake_pressed = False

        elif is_fist:
            print("Gesture: BRAKE (Fist)")
            if not brake_pressed:
                pyautogui.keyDown(BRAKE_KEY)
                brake_pressed = True
            if gas_pressed:
                pyautogui.keyUp(GAS_KEY)
                gas_pressed = False

        else:  # Neutral gesture
            print("Gesture: NEUTRAL")
            if gas_pressed:
                pyautogui.keyUp(GAS_KEY)
                gas_pressed = False
            if brake_pressed:
                pyautogui.keyUp(BRAKE_KEY)
                brake_pressed = False
    else:
        # If no hand is detected, release all keys
        if gas_pressed:
            pyautogui.keyUp(GAS_KEY)
            gas_pressed = False
        if brake_pressed:
            pyautogui.keyUp(BRAKE_KEY)
            brake_pressed = False

    cv2.imshow('Gesture Control', frame)

    if cv2.waitKey(5) & 0xFF == ord('q'):
        break

# --- Final Cleanup ---
pyautogui.keyUp(GAS_KEY)
pyautogui.keyUp(BRAKE_KEY)
cap.release()
cv2.destroyAllWindows()
print("Program stopped.")