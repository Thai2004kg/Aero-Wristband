import socket
import json
import time
import threading

class NetworkManager:
    def __init__(self, port=1234):
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("", self.port))
        self.sock.settimeout(0.5) 
        self.latest_data = {}
        self.last_receive_time = 0
        self.running = True
        self.thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.thread.start()

    def _receive_loop(self):
        while self.running:
            try:
                data, addr = self.sock.recvfrom(1024)
                decoded_data = data.decode('utf-8')
                self.latest_data = json.loads(decoded_data)
                self.last_receive_time = time.time()
            except (socket.timeout, json.JSONDecodeError):
                pass
            except Exception as e:
                pass # Bỏ print lỗi lẻ tẻ để terminal gọn gàng

    def get_latest_data(self):
        # Chờ 3 giây trước khi báo mất kết nối và trả về giá trị 0 để tránh crash main
        if time.time() - self.last_receive_time > 3.0:
            return {"status": "DISCONNECTED", "flex": 0, "gx": 0, "gy": 0, "gz": 0, "ax": 0, "ay": 0, "az": 0}
        
        self.latest_data["status"] = "CONNECTED"
        return self.latest_data

    def stop(self):
        self.running = False
        try:
            self.sock.close()
        except:
            pass