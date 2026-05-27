import cv2
import mediapipe as mp
import numpy as np
from collections import deque
import math
import os
import sys

# Constants for gesture mapping
GESTURE_DEFAULT = 'default'
GESTURE_SMILE = 'smile'
GESTURE_THINKING = 'thinking'
GESTURE_PEACE = 'peace'
GESTURE_THUMBS_UP = 'thumbs_up'
GESTURE_TIMEOUT = 'timeout'

IMAGE_PATHS = {
    GESTURE_SMILE: 'assets/new/109fb257daabe2f3db63bd7bc1944934.jpg',
    GESTURE_PEACE: 'assets/new/109fb257daabe2f3db63bd7bc1944934.jpg',
    GESTURE_DEFAULT: 'assets/new/maxresdefault.jpg',
    GESTURE_THINKING: 'assets/new/maxresdefault.jpg',
    GESTURE_THUMBS_UP: 'assets/new/7dc6efbOfe7548ae00dd6143e739f630.jpg',
    GESTURE_TIMEOUT: 'assets/new/bc3d38ffc8a2e9a574bb54d3bffa5445.jpg'
}

def load_meme_images():
    images = {}
    for gesture, path in IMAGE_PATHS.items():
        if os.path.exists(path):
            img = cv2.imread(path)
            if img is not None:
                images[gesture] = img
            else:
                images[gesture] = create_placeholder_image(f"Image load failed:\n{path}")
        else:
            images[gesture] = create_placeholder_image(f"Missing Image:\n{path}")
    return images

def create_placeholder_image(text):
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    y0, dy = 240, 30
    for i, line in enumerate(text.split('\n')):
        y = y0 + i*dy
        cv2.putText(img, line, (50, y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    return img

# --- Helper functions for gestures and expressions ---

def distance(p1, p2):
    return math.hypot(p1.x - p2.x, p1.y - p2.y)

def is_big_smile(landmarks):
    # approximate using distances
    # mouth corners: 61, 291
    # top lip: 13, bottom lip: 14
    left = landmarks[61]
    right = landmarks[291]
    top = landmarks[13]
    bottom = landmarks[14]

    width = distance(left, right)
    height = distance(top, bottom)

    # Distance between temples: 234 and 454
    face_width = distance(landmarks[234], landmarks[454])
    if face_width == 0:
        return False

    mouth_width_ratio = width / face_width
    mouth_height_ratio = height / face_width

    # Heuristics for wide and open smile
    if mouth_width_ratio > 0.35 and mouth_height_ratio > 0.15:
        return True
    return False

def is_looking_up(landmarks):
    # Nose tip (1) relative to eyes (e.g. 33 and 263) and chin (152)
    nose = landmarks[1]
    chin = landmarks[152]
    forehead = landmarks[10]

    dist_nose_chin = distance(nose, chin)
    dist_nose_forehead = distance(nose, forehead)

    if dist_nose_forehead == 0:
        return False

    ratio = dist_nose_chin / dist_nose_forehead
    # Threshold for looking up
    if ratio > 1.4:
        return True
    return False

def get_finger_states(hand_landmarks):
    # 0: wrist, 1-4: thumb, 5-8: index, 9-12: middle, 13-16: ring, 17-20: pinky
    fingers = []

    # Thumb: distance from wrist (0) to tip (4) vs wrist to base (2)
    thumb_dist = distance(hand_landmarks.landmark[4], hand_landmarks.landmark[0])
    thumb_base_dist = distance(hand_landmarks.landmark[2], hand_landmarks.landmark[0])
    fingers.append(thumb_dist > thumb_base_dist * 1.2) # Thumb

    # Index
    fingers.append(hand_landmarks.landmark[8].y < hand_landmarks.landmark[6].y)
    # Middle
    fingers.append(hand_landmarks.landmark[12].y < hand_landmarks.landmark[10].y)
    # Ring
    fingers.append(hand_landmarks.landmark[16].y < hand_landmarks.landmark[14].y)
    # Pinky
    fingers.append(hand_landmarks.landmark[20].y < hand_landmarks.landmark[18].y)

    return fingers

def is_peace_sign(finger_states):
    # index and middle up, ring and pinky down
    return finger_states[1] and finger_states[2] and not finger_states[3] and not finger_states[4]

def is_thumbs_up(finger_states, hand_landmarks):
    # Thumb up, all fingers curled
    if finger_states[0] and not finger_states[1] and not finger_states[2] and not finger_states[3] and not finger_states[4]:
        wrist = hand_landmarks.landmark[0]
        thumb_tip = hand_landmarks.landmark[4]
        # ensure thumb is pointing UP (y is smaller)
        if thumb_tip.y < wrist.y:
            return True
    return False

def is_timeout_gesture(multi_hand_landmarks):
    if len(multi_hand_landmarks) < 2:
        return False

    hand1 = multi_hand_landmarks[0]
    hand2 = multi_hand_landmarks[1]

    for stem_hand, bar_hand in [(hand1, hand2), (hand2, hand1)]:
        stem_tip = stem_hand.landmark[8]
        bar_palm = bar_hand.landmark[9]

        dist = distance(stem_tip, bar_palm)

        if dist < 0.1: # normalized coordinates threshold
            return True

    return False

def main():
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("\n" + "="*60)
        print("ERROR: Cannot open webcam.")
        print("Please ensure you are running this from a Windows terminal")
        print("(Command Prompt or PowerShell) and NOT from within WSL2.")
        print("WSL2 does not natively have direct access to your USB webcam.")
        print("="*60 + "\n")
        sys.exit(1)

    mp_face_mesh = mp.solutions.face_mesh
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

    face_mesh = mp_face_mesh.FaceMesh(
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5)

    hands = mp_hands.Hands(
        max_num_hands=2,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5)

    # Styles
    # White dots for face landmarks
    face_landmark_spec = mp_drawing.DrawingSpec(color=(255, 255, 255), thickness=1, circle_radius=1)

    # Pink lines/dots for hands (BGR: 203, 192, 255 is pinkish)
    hand_landmark_spec = mp_drawing.DrawingSpec(color=(203, 192, 255), thickness=2, circle_radius=2)
    hand_connection_spec = mp_drawing.DrawingSpec(color=(180, 105, 255), thickness=2)

    history_len = 7
    gesture_history = deque([GESTURE_DEFAULT] * history_len, maxlen=history_len)

    current_meme = GESTURE_DEFAULT
    meme_images = load_meme_images()

    print("Press ESC to exit.")

    while cap.isOpened():
        success, image = cap.read()
        if not success:
            print("Ignoring empty camera frame.")
            continue

        # Flip horizontally
        image = cv2.flip(image, 1)

        # Convert the BGR image to RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        # Process
        face_results = face_mesh.process(image_rgb)
        hands_results = hands.process(image_rgb)

        detected_gesture = GESTURE_DEFAULT

        # Hand Detection First (override face if hands are doing something)
        if hands_results.multi_hand_landmarks:
            for hand_landmarks in hands_results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(
                    image,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                    hand_landmark_spec,
                    hand_connection_spec)

            if is_timeout_gesture(hands_results.multi_hand_landmarks):
                detected_gesture = GESTURE_TIMEOUT
            else:
                for hand_landmarks in hands_results.multi_hand_landmarks:
                    finger_states = get_finger_states(hand_landmarks)
                    if is_peace_sign(finger_states):
                        detected_gesture = GESTURE_PEACE
                        break
                    elif is_thumbs_up(finger_states, hand_landmarks):
                        detected_gesture = GESTURE_THUMBS_UP
                        break

        # Face Detection
        if face_results.multi_face_landmarks:
            for face_landmarks in face_results.multi_face_landmarks:
                mp_drawing.draw_landmarks(
                    image=image,
                    landmark_list=face_landmarks,
                    connections=None, # Only draw points
                    landmark_drawing_spec=face_landmark_spec)

            if detected_gesture == GESTURE_DEFAULT:
                face = face_results.multi_face_landmarks[0].landmark
                if is_big_smile(face):
                    detected_gesture = GESTURE_SMILE
                elif is_looking_up(face):
                    detected_gesture = GESTURE_THINKING

        # Update history
        gesture_history.append(detected_gesture)

        # Check if same gesture 7 times in a row
        if len(set(gesture_history)) == 1:
            current_meme = gesture_history[0]

        cv2.imshow('MemeCV - Webcam', image)

        meme_img = meme_images.get(current_meme)
        if meme_img is not None:
            # Resize for consistent display
            meme_display = cv2.resize(meme_img, (640, 480))
            cv2.imshow('MemeCV - Meme Image', meme_display)

        if cv2.waitKey(5) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
