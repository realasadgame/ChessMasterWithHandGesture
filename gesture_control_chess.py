import cv2
import mediapipe as mp
import pyautogui
import math
import numpy as np

# --- Configuration ---
# Screen dimensions for mapping hand movements
SCREEN_WIDTH, SCREEN_HEIGHT = pyautogui.size()
# Camera resolution
CAMERA_WIDTH, CAMERA_HEIGHT = 640, 480
# Smoothing factor to reduce cursor jitter (0 = no smoothing, 1 = no movement)
SMOOTHING = 0.2

# --- Initialization ---
# Initialize MediaPipe Hands solution
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,  # Process a video stream, not static images
    max_num_hands=1,  # Track only one hand
    min_detection_confidence=0.7,  # Minimum confidence for hand detection
    min_tracking_confidence=0.7  # Minimum confidence for hand tracking
)
# Utility to draw hand landmarks and connections
mp_drawing = mp.solutions.drawing_utils

# Initialize video capture from the default camera
cap = cv2.VideoCapture(0)
cap.set(3, CAMERA_WIDTH)
cap.set(4, CAMERA_HEIGHT)

# --- State Variables ---
# Flag to track if the mouse button is currently held down
mouse_button_down = False
# Previous mouse coordinates for smoothing
prev_mouse_x, prev_mouse_y = pyautogui.position()

print("Gesture Controller is running...")
print("Make a fist to drag, and open your hand to release.")
print("Press 'q' to quit.")

# --- Main Loop ---
try:
    while cap.isOpened():
        # Read a frame from the camera
        success, frame = cap.read()
        if not success:
            print("Ignoring empty camera frame.")
            continue

        # Flip the frame horizontally for a natural mirror-like view
        frame = cv2.flip(frame, 1)
        # Convert the BGR frame to RGB, as MediaPipe requires RGB input
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Process the frame to find hand landmarks
        results = hands.process(rgb_frame)

        # Check if any hands were detected
        if results.multi_hand_landmarks:
            # Get the landmarks for the first detected hand
            hand_landmarks = results.multi_hand_landmarks[0]

            # --- Draw the hand skeleton on the frame for visual feedback ---
            mp_drawing.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS,
                # Landmarks (dots) ko white color mein dikhayein
                mp_drawing.DrawingSpec(color=(255, 255, 255), thickness=2, circle_radius=4),
                # Connections (lines) ko red color mein dikhayein
                mp_drawing.DrawingSpec(color=(0, 0, 255), thickness=2, circle_radius=2)
            )

            # --- Get Key Landmark Positions ---
            index_tip_y = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_TIP].y
            index_pip_y = hand_landmarks.landmark[mp_hands.HandLandmark.INDEX_FINGER_PIP].y
            middle_tip_y = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_TIP].y
            middle_pip_y = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_PIP].y
            ring_tip_y = hand_landmarks.landmark[mp_hands.HandLandmark.RING_FINGER_TIP].y
            ring_pip_y = hand_landmarks.landmark[mp_hands.HandLandmark.RING_FINGER_PIP].y
            pinky_tip_y = hand_landmarks.landmark[mp_hands.HandLandmark.PINKY_TIP].y
            pinky_pip_y = hand_landmarks.landmark[mp_hands.HandLandmark.PINKY_PIP].y

            # Use the center of the palm as the main control point for the cursor
            control_point = hand_landmarks.landmark[mp_hands.HandLandmark.MIDDLE_FINGER_MCP]

            # --- Gesture Detection for Fist ---
            # A fist is detected if all four fingertips are below their middle joints (PIP)
            is_fist = (index_tip_y > index_pip_y and
                       middle_tip_y > middle_pip_y and
                       ring_tip_y > ring_pip_y and
                       pinky_tip_y > pinky_pip_y)

            # --- Mouse Control Logic ---
            # If a fist is made and the mouse is not already down, press the mouse down (start drag)
            if is_fist and not mouse_button_down:
                pyautogui.mouseDown(button='left')
                mouse_button_down = True
                print("Drag Started (Fist)")

            # If the hand is open and the mouse is down, release the mouse (end drag)
            if not is_fist and mouse_button_down:
                pyautogui.mouseUp(button='left')
                mouse_button_down = False
                print("Drag Ended (Hand Open)")

            # --- Cursor Movement ---
            # Map the hand's x and y coordinates (from 0.0-1.0) to the screen's width and height
            target_mouse_x = np.interp(control_point.x, [0.1, 0.9], [0, SCREEN_WIDTH])
            target_mouse_y = np.interp(control_point.y, [0.1, 0.9], [0, SCREEN_HEIGHT])

            # Apply smoothing to make the cursor movement less jittery
            current_mouse_x = prev_mouse_x + (target_mouse_x - prev_mouse_x) * (1 - SMOOTHING)
            current_mouse_y = prev_mouse_y + (target_mouse_y - prev_mouse_y) * (1 - SMOOTHING)

            # Move the mouse to the new smoothed coordinates
            pyautogui.moveTo(current_mouse_x, current_mouse_y)

            # Update the previous mouse position for the next frame's smoothing calculation
            prev_mouse_x, prev_mouse_y = current_mouse_x, current_mouse_y

        # --- Keyboard Input to Quit ---
        key = cv2.waitKey(5) & 0xFF
        if key == ord('q'):
            break

        # Display the camera feed in a window
        cv2.imshow('Gesture Chess Controller', frame)

finally:
    # Release resources when the loop is exited
    cap.release()
    cv2.destroyAllWindows()
    print("Gesture Controller stopped.")
