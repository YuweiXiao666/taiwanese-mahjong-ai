# websocket_test.py
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QThread, Signal
import websocket
import json
import sys

class WebSocketThread(QThread):
    message_received = Signal(dict)

    def __init__(self, room_id):
        super().__init__()
        self.room_id = room_id

    def on_message(self, ws, message):
        print("[WS] 收到：", message)
        try:
            data = json.loads(message)
            self.message_received.emit(data)
        except Exception as e:
            print("JSON 解析錯誤：", e)

    def run(self):
        url = f"ws://127.0.0.1:8000/ws/games/{self.room_id}"
        print(f"[WS] 嘗試連線到 {url}")
        self.ws = websocket.WebSocketApp(
            url,
            on_message=self.on_message
        )
        self.ws.run_forever()

if __name__ == "__main__":
    app = QApplication(sys.argv)

    room_id = 1  # 你可以換成後端啟動的房間號碼
    ws_thread = WebSocketThread(room_id)
    ws_thread.start()

    sys.exit(app.exec())
