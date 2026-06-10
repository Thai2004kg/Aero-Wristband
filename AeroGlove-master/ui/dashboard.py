import flet as ft
import cv2
import base64

TRANSPARENT_IMG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="

class DashboardView:
    def __init__(self, page: ft.Page, fusion_engine=None):
        self.page = page
        self.fusion = fusion_engine

        self.webcam_img = ft.Image(
            src_base64=TRANSPARENT_IMG, width=640, height=480, 
            fit=ft.ImageFit.CONTAIN, gapless_playback=True
        )

        self.loading_ui = ft.Container(
            width=640, height=480, bgcolor="#1a1c1e", border_radius=12, 
            alignment=ft.alignment.center,
            content=ft.Column([
                ft.ProgressRing(color=ft.colors.CYAN, stroke_width=4),
                ft.Container(height=10),
                ft.Text("Đang khởi động Camera...", color=ft.colors.GREY_400, size=14, weight="w500")
            ], alignment="center", horizontal_alignment="center")
        )

        self.status_indicator = ft.Container(
            content=ft.Text("SYSTEM: DISCONNECTED", size=11, weight="bold", color="white"),
            padding=ft.padding.symmetric(horizontal=15, vertical=8),
            bgcolor=ft.colors.RED_700, 
            border_radius=20,
            animate=ft.animation.Animation(300, ft.AnimationCurve.EASE_OUT)
        )

        self.flex_bar = ft.ProgressBar(
            width=250, color="cyan", bgcolor="#2d3035", value=0, height=8
        )

        self.ai_mode_text = ft.Text("Tự động nhận diện ngữ cảnh", color="cyan", size=14, weight="bold")

        self.setup_dialogs()

    def setup_dialogs(self):
        self.calib_val_text = ft.Text("0", size=50, weight="bold", color=ft.colors.CYAN)
        self.threshold_slider = ft.Slider(min=0, max=4095, divisions=40, value=2500, label="{value}",
                                          active_color="cyan", on_change=self.on_threshold_change)
        self.threshold_label = ft.Text("Ngưỡng click: 2500", size=14, weight="w500")
        self.speed_slider = ft.Slider(min=1, max=10, divisions=9, value=5, label="{value}", active_color="orange",
                                      on_change=self.on_speed_change)
        self.speed_label = ft.Text("Tốc độ chuột: 5", size=14, weight="w500")

        self.calib_dialog = ft.AlertDialog(
            title=ft.Text("Cài đặt Độ nhạy", size=20, weight="bold"),
            content=ft.Container(
                width=400, height=380, padding=10,  # <-- Đã tăng chiều cao lên 380
                content=ft.Column([
                    ft.Text("Giá trị cảm biến (Flex):", size=14, color="grey"),
                    ft.Row([ft.Icon(ft.icons.TOUCH_APP, color="cyan", size=30), self.calib_val_text],
                           alignment="center"),
                    ft.Divider(color="grey"),
                    ft.Row([ft.Icon(ft.icons.TUNE, color="cyan"), self.threshold_label]), self.threshold_slider,
                    ft.Divider(color="grey"),
                    ft.Row([ft.Icon(ft.icons.SPEED, color="orange"), self.speed_label]), self.speed_slider
                ], spacing=15, tight=True) # <-- Thêm tight=True để gom gọn nội dung
            ),
            actions=[ft.TextButton("Đóng", on_click=self.close_calib_dialog)]
        )
        self.page.overlay.append(self.calib_dialog)

    def build(self):
        return ft.Container(
            padding=30,
            content=ft.Column([
                ft.Row([
                    ft.Row([ft.Icon(ft.icons.VIBRATION, color="cyan", size=32),
                            ft.Text("AEROGLOVE CONTROL", size=26, weight="900")]),
                    self.status_indicator
                ], alignment="spaceBetween"),
                ft.Divider(height=30, color="#2d3035"),
                ft.Row([
                    ft.Container(
                        border=ft.border.all(2, "#2d3035"), border_radius=16, bgcolor="black",
                        content=ft.Stack([self.loading_ui, self.webcam_img], width=640, height=480)
                    ),
                    ft.Container(
                        expand=True, padding=ft.padding.only(left=40),
                        content=ft.Column([
                            ft.Container(
                                padding=20, border_radius=12, bgcolor="#1a1c1e", border=ft.border.all(1, "#2d3035"),
                                content=ft.Column([ft.Text("TRẠNG THÁI CẢM BIẾN", size=11, color="grey", weight="bold"),
                                                   ft.Container(height=5), self.flex_bar])
                            ),
                            ft.Container(height=20),
                            ft.Row([ft.Icon(ft.icons.AUTO_AWESOME, color="cyan"), self.ai_mode_text]),
                            ft.Container(height=20),
                            ft.ElevatedButton(
                                text="Cài đặt Độ nhạy", icon=ft.icons.TUNE, on_click=self.open_calibration,
                                width=250, height=50,
                                style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10),
                                                     bgcolor={"": "#263238", "hovered": "#37474F"}, color="white")
                            ),
                        ], alignment="center", spacing=15)
                    )
                ], vertical_alignment="start", expand=True)
            ])
        )

    def update_frame(self, frame):
        try:
            if self.loading_ui.visible:
                self.loading_ui.visible = False
                self.loading_ui.update()
            small = cv2.resize(frame, (320, 240), interpolation=cv2.INTER_NEAREST)
            _, buf = cv2.imencode(".jpg", small)
            self.webcam_img.src_base64 = base64.b64encode(buf).decode("utf-8")
            self.webcam_img.update()
        except:
            pass

    def on_speed_change(self, e):
        v = int(e.control.value)
        self.speed_label.value = f"Tốc độ: {v}"
        self.speed_label.update()
        if self.fusion: self.fusion.set_mouse_speed(v)

    def update_sensor_ui(self, v, s):
        if self.calib_dialog.open: 
            self.calib_val_text.value = str(v)
            self.calib_val_text.update()
        try:
            self.flex_bar.value = min(max(v / 4095, 0), 1)
            self.flex_bar.update()
            
            status_text = s if isinstance(s, str) else "READY"
            self.status_indicator.content.value = f"SYSTEM: {status_text}"
            
            if "DISCONNECTED" in status_text:
                self.status_indicator.bgcolor = ft.colors.RED_700
            else:
                is_active = any(x in status_text.upper() for x in ["ACTIVE", "CLICK", "NEXT", "BACK", "HOLDING", "SCROLL", "ZOOM"])
                self.status_indicator.bgcolor = ft.colors.GREEN_600 if is_active else ft.colors.ORANGE_800
            self.status_indicator.update()
        except: pass

    def open_calibration(self, e):
        self.calib_dialog.open = True
        self.page.update()

    def close_calib_dialog(self, e):
        self.calib_dialog.open = False
        self.page.update()

    def on_threshold_change(self, e):
        v = int(e.control.value)
        self.threshold_label.value = f"Ngưỡng: {v}"
        self.threshold_label.update()
        if self.fusion: self.fusion.set_click_threshold(v)