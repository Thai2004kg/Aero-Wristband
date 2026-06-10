import cv2
import mediapipe as mp
import threading
import time

class VisionEngine:
    def __init__(self):
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            min_detection_confidence=0.7,
            min_tracking_confidence=0.5,
            max_num_hands=1
        )
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
        self.running = True
        self.current_frame = None
        self.current_landmarks = None
        self.lock = threading.Lock()
        
        self.thread = threading.Thread(target=self._update_camera_loop, daemon=True)
        self.thread.start()

    def _update_camera_loop(self):
        while self.running:
            success, frame = self.cap.read()
            if not success:
                time.sleep(0.01)
                continue
            
            # Lật ngược hình ảnh như soi gương
            frame = cv2.flip(frame, 1)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands.process(frame_rgb)
            
            if results.multi_hand_landmarks:
                hand_landmarks = results.multi_hand_landmarks[0]
                # Vẽ 21 điểm và đường nối lên frame
                self.mp_drawing.draw_landmarks(
                    frame, 
                    hand_landmarks, 
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing.DrawingSpec(color=(0, 255, 255), thickness=2, circle_radius=2),
                    self.mp_drawing.DrawingSpec(color=(255, 0, 0), thickness=2, circle_radius=2)
                )
                landmarks_data = hand_landmarks.landmark
            else:
                landmarks_data = None
            
            with self.lock:
                self.current_frame = frame
                self.current_landmarks = landmarks_data
            
            time.sleep(0.01)

    def get_frame(self):
        with self.lock:
            if self.current_frame is None:
                return None, None
            return self.current_frame.copy(), self.current_landmarks

    def release(self):
        self.running = False
        if self.thread.is_alive():
            self.thread.join(timeout=1)
        self.cap.release()