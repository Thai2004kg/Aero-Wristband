import flet as ft
import json
import os
import time
import cv2
import math
import base64
from core.vision_engine import VisionEngine
from core.fusion import DataFusionProcessor
from connections.network_manager import NetworkManager
import mouse

CONFIG_FILE = "config.json"

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except:
            pass
    return {"click_threshold": 2500, "mouse_speed": 5}

def save_config(config_data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config_data, f)

def main(page: ft.Page):
    page.title = "AeroGlove Dashboard"
    page.window_width = 1050
    page.window_height = 700
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    
    config = load_config()
    vision = VisionEngine()
    network = NetworkManager(port=1234)
    fusion = DataFusionProcessor(mouse, network)
    
    fusion.set_click_threshold(config["click_threshold"])
    fusion.set_mouse_speed(config["mouse_speed"])

    status_text = ft.Text("Trạng thái: Khởi động...", size=20, weight=ft.FontWeight.BOLD)
    cam_image = ft.Image(width=640, height=480, fit=ft.ImageFit.CONTAIN)
    
    is_mini_mode = False
    app_mode = "NORMAL" 
    countdown_start = 0
    temp_landmarks = None
    is_listening_key = False
    current_bound_key = ""

    def on_keyboard(e: ft.KeyboardEvent):
        nonlocal is_listening_key, current_bound_key
        if is_listening_key:
            keys = []
            if e.ctrl: keys.append("ctrl")
            if e.shift: keys.append("shift")
            if e.alt: keys.append("alt")
            if e.meta: keys.append("windows")
            
            if e.key not in ["Control", "Shift", "Alt", "Meta"]:
                keys.append(e.key.lower())
            
            hotkey_str = "+".join(keys)
            if hotkey_str:
                current_bound_key = hotkey_str
                btn_bind.text = f"Phím đã gán: {hotkey_str}"
                btn_bind.color = ft.colors.GREEN
                is_listening_key = False
                page.update()
    
    page.on_keyboard_event = on_keyboard

    gesture_list_ui = ft.Row(wrap=True)

    def update_gesture_list():
        gesture_list_ui.controls.clear()
        if not fusion.ai.gestures:
            gesture_list_ui.controls.append(ft.Text("Chưa có cử chỉ nào", color=ft.colors.GREY))
        else:
            for cmd in fusion.ai.gestures.keys():
                gesture_list_ui.controls.append(
                    ft.Chip(
                        label=ft.Text(cmd),
                        on_delete=lambda e, c=cmd: delete_gesture(c)
                    )
                )
        page.update()

    def delete_gesture(cmd):
        if cmd in fusion.ai.gestures:
            del fusion.ai.gestures[cmd]
            fusion.ai._save_db()
            update_gesture_list()

    def on_threshold_change(e):
        val = int(e.control.value)
        fusion.set_click_threshold(val)
        config["click_threshold"] = val
        save_config(config)

    def on_speed_change(e):
        val = int(e.control.value)
        fusion.set_mouse_speed(val)
        config["mouse_speed"] = val
        save_config(config)

    def toggle_mini_mode(e):
        nonlocal is_mini_mode
        is_mini_mode = not is_mini_mode
        if is_mini_mode:
            page.window_width = 300
            page.window_height = 150
            page.window_always_on_top = True
            right_panel.visible = False
            cam_image.visible = False 
            btn_mini.text = "Mở rộng"
            page.vertical_alignment = ft.MainAxisAlignment.START
        else:
            page.window_width = 1050
            page.window_height = 700
            page.window_always_on_top = False
            right_panel.visible = True
            cam_image.visible = True 
            btn_mini.text = "Thu nhỏ"
            page.vertical_alignment = ft.MainAxisAlignment.CENTER
        page.update()

    def start_learning(e):
        nonlocal app_mode, countdown_start, current_bound_key
        app_mode = "COUNTDOWN"
        countdown_start = time.time()
        current_bound_key = ""
        btn_bind.text = "Bấm để gán phím..."
        btn_bind.color = ft.colors.WHITE
        controls_container.visible = False
        gesture_container.visible = False
        test_panel.visible = False
        page.update()

    def listen_for_key(e):
        nonlocal is_listening_key
        is_listening_key = True
        btn_bind.text = "Đang chờ phím..."
        btn_bind.color = ft.colors.YELLOW
        page.update()

    def save_gesture(e):
        nonlocal app_mode, temp_landmarks, current_bound_key
        if current_bound_key and temp_landmarks:
            fusion.ai.learn(temp_landmarks, current_bound_key)
            update_gesture_list()
        cancel_learning(None)

    def cancel_learning(e):
        nonlocal app_mode, temp_landmarks, is_listening_key
        app_mode = "NORMAL"
        temp_landmarks = None
        is_listening_key = False
        controls_container.visible = True
        gesture_container.visible = True
        test_panel.visible = False
        page.update()

    slider_threshold = ft.Slider(min=1000, max=4000, value=config["click_threshold"], divisions=30, label="{value}", on_change=on_threshold_change)
    slider_speed = ft.Slider(min=1, max=10, value=config["mouse_speed"], divisions=9, label="{value}", on_change=on_speed_change)
    
    btn_mini = ft.ElevatedButton(text="Thu nhỏ", on_click=toggle_mini_mode)
    btn_learn = ft.ElevatedButton(text="Tạo cử chỉ mới", on_click=start_learning)
    
    controls_container = ft.Column([
        ft.Text("Cài đặt cơ bản", weight=ft.FontWeight.BOLD),
        ft.Text("Ngưỡng Click:"),
        slider_threshold,
        ft.Text("Tốc độ chuột:"),
        slider_speed,
        ft.Row([btn_mini, btn_learn])
    ])

    gesture_container = ft.Column([
        ft.Divider(),
        ft.Text("Danh sách cử chỉ:", weight=ft.FontWeight.BOLD),
        gesture_list_ui
    ])

    lbl_test_status = ft.Text("Đang chờ...", size=18)
    btn_bind = ft.ElevatedButton(text="Bấm để gán phím...", on_click=listen_for_key)
    
    test_panel = ft.Column([
        ft.Divider(),
        lbl_test_status,
        ft.Divider(),
        ft.Text("Gán phím (Keybind):"),
        btn_bind,
        ft.Row([
            ft.ElevatedButton("Lưu", on_click=save_gesture),
            ft.ElevatedButton("Hủy", on_click=cancel_learning)
        ])
    ], visible=False)

    right_panel = ft.Column([
        status_text,
        controls_container,
        test_panel,
        gesture_container
    ], width=350, alignment=ft.MainAxisAlignment.START)

    main_layout = ft.Row([
        cam_image,
        right_panel
    ], alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=ft.CrossAxisAlignment.START)

    page.add(main_layout)
    update_gesture_list()

    while True:
        frame, landmarks = vision.get_frame()
        
        if app_mode == "NORMAL":
            status = fusion.update(landmarks)
            if "AI Command" in status:
                status_text.value = status
            elif status_text.value.startswith("AI Command:"):
                pass 
            else:
                status_text.value = f"Trạng thái: {status}"
                
        elif app_mode == "COUNTDOWN":
            elapsed = time.time() - countdown_start
            remain = 3 - int(elapsed)
            if remain > 0:
                status_text.value = f"Đang đếm ngược: {remain}s..."
            else:
                if landmarks:
                    temp_landmarks = landmarks
                    app_mode = "TEST"
                    status_text.value = "Trạng thái: Đang Test Cử Chỉ"
                    test_panel.visible = True
                    page.update()
                else:
                    app_mode = "NORMAL"
                    status_text.value = "Lỗi: Không thấy tay."
                    controls_container.visible = True
                    gesture_container.visible = True
                    page.update()
                    
        elif app_mode == "TEST":
            if landmarks and temp_landmarks:
                norm_current = fusion.ai._normalize(landmarks)
                norm_saved = fusion.ai._normalize(temp_landmarks)
                dist = 0
                for i in range(21):
                    dist += math.hypot(norm_current[i][0] - norm_saved[i][0], norm_current[i][1] - norm_saved[i][1])
                dist = dist / 21
                
                if dist < 0.12:
                    lbl_test_status.value = "Trạng thái: khớp"
                    lbl_test_status.color = ft.colors.GREEN
                else:
                    lbl_test_status.value = f"Trạng thái: Chưa khớp"
                    lbl_test_status.color = ft.colors.RED
            else:
                lbl_test_status.color = ft.colors.WHITE

        if frame is not None and not is_mini_mode:
            if app_mode == "COUNTDOWN":
                cv2.putText(frame, str(remain), (280, 280), cv2.FONT_HERSHEY_SIMPLEX, 5, (0, 0, 255), 10)
            _, buffer = cv2.imencode('.png', frame)
            cam_image.src_base64 = base64.b64encode(buffer).decode('utf-8')
            
        try:
            page.update()
        except Exception:
            vision.release()
            break
        
        time.sleep(0.05)

ft.app(target=main)