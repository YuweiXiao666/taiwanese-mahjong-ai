# websocket_handler.py
import threading
import websocket
import json

class WebSocketHandler:
    def __init__(self, room_id, player_id=None, on_message_callback=None, on_open_callback=None):
        self.room_id = room_id
        self.player_id = player_id
        self.on_message_callback = on_message_callback
        self.on_open_callback = on_open_callback
        self.ws = None
        self.ws_thread = None

    def start(self):
        ws_url = f"ws://127.0.0.1:8000/ws/games/{self.room_id}?player_id={self.player_id}"  # ✅ 加入 player_id
        self.ws = websocket.WebSocketApp(
            ws_url,
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close,
            on_open=self.on_open
        )
        self.ws_thread = threading.Thread(target=self.ws.run_forever)
        self.ws_thread.daemon = True
        self.ws_thread.start()


    def on_message(self, ws, message):
        #print(f"📨 WS 收到原始訊息: {message}")
        try:
            data = json.loads(message)
            if self.on_message_callback:
                self.on_message_callback(data)
        except Exception as e:
            print(f"❌ 處理 WebSocket 訊息失敗：{e}")

    def on_error(self, ws, error):
        print(f"❌ WebSocket 錯誤：{error}")

    def on_close(self, ws, close_status_code, close_msg):
        print("🔌 WebSocket 已關閉")

    def on_open(self, ws):
        print("✅ WebSocket 已連線")
        if self.on_open_callback:
            self.on_open_callback()

    def send_json(self, data):
        try:
            if self.ws and self.ws.sock and self.ws.sock.connected:
                self.ws.send(json.dumps(data, ensure_ascii=False))
            else:
                print("❌ WebSocket 尚未連線，無法發送資料")
        except Exception as e:
            print(f"❌ 發送 WebSocket 資料失敗：{e}")


