import numpy as np
import time
import keyboard
import math
import ctypes
from core.gesture_ai import GestureAI
from core.dynamic_hand import DynamicHandAnalyzer


class DataFusionProcessor:
    def __init__(self, mouse_driver, network_manager):
        self.mouse = mouse_driver
        self.network = network_manager
        self.ai = GestureAI()
        self.hand_motion = DynamicHandAnalyzer(max_frames=15, smooth_alpha=0.35, stable_window=7)

        self.prev_x, self.prev_y = 0, 0

        user32 = ctypes.windll.user32
        self.screen_w = user32.GetSystemMetrics(0)
        self.screen_h = user32.GetSystemMetrics(1)

        self.cam_w, self.cam_h = 640, 480
        self.margin_x = 100
        self.margin_y = 80
        self.click_threshold = 2500

        self.is_flexing = False
        self.is_holding = False
        self.flex_start_time = 0
        self.last_gesture_time = 0
        self.last_scroll_y = None
        self.last_ai_trigger_time = 0
        self.last_camera_scroll_time = 0

    def set_click_threshold(self, value):
        self.click_threshold = value

    def set_mouse_speed(self, speed_level):
        max_margin = 280
        min_margin = 50
        self.margin_x = int(np.interp(speed_level, [1, 10], [min_margin, max_margin]))
        aspect_ratio = self.screen_h / self.screen_w
        active_w = self.cam_w - (self.margin_x * 2)
        active_h = active_w * aspect_ratio
        self.margin_y = int((self.cam_h - active_h) / 2)

    def _get_open_fingers(self, landmarks):
        count = 0
        if landmarks[8].y < landmarks[6].y:
            count += 1
        if landmarks[12].y < landmarks[10].y:
            count += 1
        if landmarks[16].y < landmarks[14].y:
            count += 1
        if landmarks[20].y < landmarks[18].y:
            count += 1
        return count

    def update(self, hand_landmarks):
        sensor_data = self.network.get_latest_data()
        if sensor_data.get("status") == "DISCONNECTED":
            return "DISCONNECTED"

        flex_val = int(sensor_data.get("flex", 0))
        status_text = "Idle"

        # 1. Cập nhật di chuột bằng Camera hoặc Air Mouse
        if hand_landmarks:
            status_text = self._logic_camera_mouse(hand_landmarks)
        else:
            self.hand_motion.reset()
            status_text = self._logic_air_mouse(sensor_data)

        # 2. Kiểm tra cử chỉ cảm biến (Volume, Zoom, Slide)
        sensor_gesture = self._check_sensor_gestures(sensor_data, flex_val)
        if sensor_gesture:
            status_text = sensor_gesture

        # 3. Xử lý Click (Sẽ bị chặn nếu đang thực hiện cử chỉ cảm biến)
        click_status = self._handle_flex_logic(flex_val, is_gesture_active=(sensor_gesture is not None))
        if click_status not in ["IDLE", "GESTURE_LOCKED"]:
            status_text = click_status

        return status_text

    def _check_sensor_gestures(self, data, flex_val):
        gx = int(data.get("gx", 0))
        gy = int(data.get("gy", 0))
        gz = int(data.get("gz", 0))
        current_time = time.time()

        # Trượt slide trái/phải (Không cần cong ngón tay, dùng trục Z)
        if abs(gz) > 12000 and (current_time - self.last_gesture_time > 0.8):
            if gz > 12000:
                keyboard.press_and_release('right')
            else:
                keyboard.press_and_release('left')
            self.last_gesture_time = current_time
            return "SLIDE"

        # Volume & Zoom (Bắt buộc phải cong ngón tay)
        if flex_val > self.click_threshold:
            # Xoay cổ tay (Trục X) -> Âm lượng
            if abs(gx) > 10000 and (current_time - self.last_gesture_time > 0.1):
                if gx > 10000:
                    keyboard.press_and_release('volume down')
                else:
                    keyboard.press_and_release('volume up')
                self.last_gesture_time = current_time
                return "VOLUME"

            # Gập cổ tay (Trục Y) -> Zoom
            if abs(gy) > 10000 and (current_time - self.last_gesture_time > 0.1):
                keyboard.press('ctrl')
                if gy > 10000:
                    if hasattr(self.mouse, 'wheel'):
                        self.mouse.wheel(-1)
                else:
                    if hasattr(self.mouse, 'wheel'):
                        self.mouse.wheel(1)
                keyboard.release('ctrl')
                self.last_gesture_time = current_time
                return "ZOOM"

        return None

    def _logic_camera_mouse(self, landmarks):
        motion = self.hand_motion.update(landmarks)
        if motion is None:
            return "AI Tracking"

        # Dùng landmark đã làm mượt thay vì landmark thô của đúng 1 frame.
        landmarks = motion["landmarks"]
        fingers = motion["stable_fingers"]

        if landmarks[0].y > 0.8:
            return "RESTING ON DESK"

        # Nếu không còn ở chế độ 2 ngón thì reset trạng thái cuộn.
        if fingers != 2:
            self.last_scroll_y = None

        # Cuộn web động: xét chuyển động của 2 đầu ngón trong vài frame gần nhất.
        if fingers == 2:
            if motion["ready"] and motion["two_finger_close"]:
                index_dx, index_dy = motion["index_delta"]
                middle_dx, middle_dy = motion["middle_delta"]
                avg_dy = (index_dy + middle_dy) / 2

                current_time = time.time()
                if abs(avg_dy) > 0.025 and (current_time - self.last_camera_scroll_time > 0.08):
                    # Trong ảnh camera, y tăng nghĩa là tay đi xuống. Wheel âm là cuộn xuống.
                    scroll_dir = -1 if avg_dy > 0 else 1
                    scroll_steps = int(max(1, min(4, abs(avg_dy) * 90)))

                    if hasattr(self.mouse, 'wheel'):
                        self.mouse.wheel(scroll_dir * scroll_steps)
                    elif hasattr(self.mouse, 'scroll'):
                        self.mouse.scroll(scroll_dir * scroll_steps)

                    self.last_camera_scroll_time = current_time
                    return "DYNAMIC SCROLL"

            return "SCROLL READY"

        # Custom gesture cũ vẫn giữ, nhưng dùng pose đã ổn định hơn.
        # Lưu ý: hàm đếm ngón của project chỉ đếm 4 ngón, không đếm ngón cái.
        if fingers in [0, 4, 5]:
            command = self.ai.predict(landmarks)
            current_time = time.time()
            if command and (current_time - self.last_ai_trigger_time > 1.5):
                try:
                    keyboard.press_and_release(command)
                except:
                    pass
                self.last_ai_trigger_time = current_time
                return f"AI Command: {command}"

        # Di chuyển chuột động: chỉ chạy khi trạng thái 1 ngón ổn định qua nhiều frame.
        if fingers == 1:
            x = landmarks[8].x
            y = landmarks[8].y
            cam_x = max(self.margin_x, min(x * self.cam_w, self.cam_w - self.margin_x))
            cam_y = max(self.margin_y, min(y * self.cam_h, self.cam_h - self.margin_y))

            active_w = self.cam_w - (2 * self.margin_x)
            active_h = self.cam_h - (2 * self.margin_y)

            target_x = ((cam_x - self.margin_x) / active_w) * self.screen_w
            target_y = ((cam_y - self.margin_y) / active_h) * self.screen_h

            # Lần đầu vào camera mode thì khởi tạo tại vị trí hiện tại, tránh kéo từ (0,0).
            if self.prev_x == 0 and self.prev_y == 0:
                self.prev_x, self.prev_y = target_x, target_y

            distance = math.hypot(target_x - self.prev_x, target_y - self.prev_y)

            # Dead zone nhỏ để giảm rung khi tay gần như đứng yên.
            if distance < 2.5:
                return "AI Mouse Stable"

            dynamic_smooth = max(1.8, min(12.0, 70.0 / (distance + 1)))

            curr_x = self.prev_x + (target_x - self.prev_x) / dynamic_smooth
            curr_y = self.prev_y + (target_y - self.prev_y) / dynamic_smooth

            self.mouse.move(int(curr_x), int(curr_y))
            self.prev_x, self.prev_y = curr_x, curr_y

            return "DYNAMIC MOUSE ACTIVE"

        return "AI Tracking"

    def _logic_air_mouse(self, data):
        gx = int(data.get("gx", 0))
        gz = int(data.get("gz", 0))
        deadzone = 400
        sensitivity = 200
        move_x = 0
        move_y = 0
        if abs(gz) > deadzone:
            move_x = -(gz / sensitivity)
        if abs(gx) > deadzone:
            move_y = (gx / sensitivity)

        if move_x != 0 or move_y != 0:
            target_x = self.prev_x + move_x
            target_y = self.prev_y + move_y
            target_x = max(0, min(target_x, self.screen_w))
            target_y = max(0, min(target_y, self.screen_h))

            distance = math.hypot(target_x - self.prev_x, target_y - self.prev_y)
            dynamic_smooth = max(1.1, min(5.0, 30.0 / (distance + 1)))

            curr_x = self.prev_x + (target_x - self.prev_x) / dynamic_smooth
            curr_y = self.prev_y + (target_y - self.prev_y) / dynamic_smooth

            if hasattr(self.mouse, 'move'):
                self.mouse.move(int(curr_x), int(curr_y))

            self.prev_x, self.prev_y = curr_x, curr_y
            return "Air Mouse Active"
        return "Air Mouse Idle"

    def _handle_flex_logic(self, val, is_gesture_active):
        if is_gesture_active:
            if self.is_holding:
                self.is_holding = False
                if hasattr(self.mouse, 'release'):
                    self.mouse.release()
            return "GESTURE_LOCKED"

        current_time = time.time()
        if val > self.click_threshold:
            if not self.is_flexing:
                self.is_flexing = True
                self.flex_start_time = current_time
            else:
                if (current_time - self.flex_start_time) > 0.25 and not self.is_holding:
                    self.is_holding = True
                    self.mouse.press() if hasattr(self.mouse, 'press') else self.mouse.click()
                    return "HOLDING"
        else:
            if self.is_flexing:
                duration = current_time - self.flex_start_time
                self.is_flexing = False
                if self.is_holding:
                    self.is_holding = False
                    if hasattr(self.mouse, 'release'):
                        self.mouse.release()
                    return "RELEASED"
                elif duration < 0.25:
                    self.mouse.click()
                    return "CLICK"
        return "IDLE"
