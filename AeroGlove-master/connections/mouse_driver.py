import pyautogui


class MouseDriver:
    def __init__(self):
        # Tắt tính năng Fail-Safe để tránh crash khi chuột chạy ra góc màn hình
        pyautogui.FAILSAFE = False

        # Lấy kích thước màn hình hiện tại
        self.screen_w, self.screen_h = pyautogui.size()
        print(f"MouseDriver Ready: {self.screen_w}x{self.screen_h}")

    def get_screen_size(self):
        return self.screen_w, self.screen_h

    def move(self, x, y):
        try:
            # Đảm bảo tọa độ nằm trong màn hình (tránh lỗi out of bounds)
            target_x = max(0, min(x, self.screen_w - 1))
            target_y = max(0, min(y, self.screen_h - 1))

            # Di chuyển chuột (_pause=False giúp mượt hơn)
            pyautogui.moveTo(target_x, target_y, _pause=False)
        except Exception:
            pass

    def click(self):
        try:
            pyautogui.click()
        except Exception:
            pass

    def scroll(self, steps):
        try:
            pyautogui.scroll(steps)
        except Exception:
            pass


    def press_key(self, key_name):
        """Dùng cho chế độ Slide (bấm nút mũi tên phải)"""
        pyautogui.press(key_name)

    def change_volume(self, direction):
        """Dùng cho tính năng Âm lượng"""
        if direction == "up":
            pyautogui.press("volumeup")
        elif direction == "down":
            pyautogui.press("volumedown")

    def go_back(self):
        """Dùng cho tính năng Back"""
        pyautogui.hotkey('alt', 'left')

    def scroll(self, amount):
        try:
            if hasattr(self, 'mouse'):
                self.mouse.scroll(0, amount)
            else:
                import pyautogui
                pyautogui.scroll(amount * 120) # Nhân hệ số để cuộn mượt hơn
        except Exception as e:
            pass    