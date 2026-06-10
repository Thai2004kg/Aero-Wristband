import flet as ft

class InstructionView:
    def __init__(self, mode="mouse", active_features=None):
        self.mode = mode
        self.active_features = active_features if active_features else []

    def build_ui(self):
        # GridView hiển thị các tấm thẻ hướng dẫn
        grid = ft.GridView(expand=1, runs_count=3, max_extent=300, spacing=20)

        # Danh sách hướng dẫn cơ bản
        display_list = [
            {"title": "Di chuyển", "desc": "Giữ tay thẳng để di chuyển chuột.", "img": "/1.jpeg"},
            {"title": "Click Trái", "desc": "Gập ngón trỏ dứt khoát để Click.", "img": "/2.jpeg"},
        ]

        if self.mode == "ppt":
            display_list = [
                {"title": "Laser ảo", "desc": "Di chuyển tay để trỏ Laser.", "img": "/1.jpeg"},
                {"title": "Next Slide", "desc": "Gập ngón trỏ để qua Slide.", "img": "/2.jpeg"},
            ]

        # Duyệt và tạo Card cho từng mục
        for item in display_list:
            grid.controls.append(
                ft.Card(
                    content=ft.Container(
                        padding=15,
                        content=ft.Column([
                            ft.Text(item["title"], size=16, weight="bold", color=ft.colors.CYAN_200),
                            # Lưu ý: folder 'assets' phải chứa các file ảnh 1.jpeg, 2.jpeg...
                            ft.Image(src=item["img"], border_radius=8, height=120, fit="cover"),
                            ft.Text(item["desc"], size=12, color=ft.colors.GREY_400, text_align="center"),
                        ], horizontal_alignment="center")
                    )
                )
            )
        return grid