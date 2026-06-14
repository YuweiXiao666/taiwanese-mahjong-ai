import sys
import requests
import json
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel,
    QListWidget, QListWidgetItem, QGraphicsOpacityEffect,
    QMessageBox, QInputDialog
)
from PySide6.QtGui import QColor
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QRect, QTimer, Signal
from PySide6.QtUiTools import QUiLoader

from main import MahjongWindow
from ai_bot import AIBot
from websocket_handler import WebSocketHandler

API_URL = "http://127.0.0.1:8000"


class StartWindow(QWidget):
    open_game_signal = Signal(dict)  # 用來安全地從 WS thread 開 GUI

    def __init__(self):
        super().__init__()

        ui_file = Path(__file__).parent / "start_window.ui"
        loader = QUiLoader()
        self.ui = loader.load(ui_file, self)

        self.setWindowTitle("麻將遊戲啟動器")
        self.setFixedSize(500, 600)
        self.setStyleSheet("""
            QWidget {
                background-color: #3A7040;
                color: #333333;
                font-family: 'Microsoft JhengHei', Arial, sans-serif;
            }
            QLabel#titleLabel {
                font-size: 32px;
                font-weight: bold;
                color: #FFFFFF;
            }
            QLabel#statusLabel {
                font-size: 14px;
                color: #333333;
                background-color: rgba(255, 255, 255, 0.3);
                border-radius: 6px;
                padding: 8px;
            }
            QListWidget {
                background-color: rgba(255, 255, 255, 0.2);
                border-radius: 8px;
                padding: 5px;
                color: #333333;
                font-size: 14px;
            }
            QGroupBox {
                border: 1px solid rgba(255, 255, 255, 0.3);
                border-radius: 8px;
                margin-top: 15px;
                font-weight: bold;
                color: #FFFFFF;
                font-size: 14px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top center;
                padding: 0 3px;
                color: #FFFFFF;
            }
            QPushButton {
                background-color: #E0E0E0;
                border: 1px solid #CCCCCC;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                color: #333333;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #F0C05A;
                color: #333333;
            }
            QPushButton:pressed {
                background-color: #D9A441;
            }
            QPushButton:disabled {
                background-color: #A0A0A0;
                color: #666666;
                border: 1px solid #999999;
            }
        """)
        # === UI 元件 ===
        self.titleLabel = self.ui.findChild(QLabel, "titleLabel")
        self.statusLabel = self.ui.findChild(QLabel, "statusLabel")
        self.playersList = self.ui.findChild(QListWidget, "playersList")

        self.createBtn = self.ui.findChild(QPushButton, "createBtn")
        self.joinBtn = self.ui.findChild(QPushButton, "joinBtn")
        self.addAiBtn = self.ui.findChild(QPushButton, "addAiBtn")
        self.startBtn = self.ui.findChild(QPushButton, "startBtn")

        # === 動態新增「加入房間」按鈕 ===
        self.joinRoomBtn = QPushButton("加入房間")
        self.joinRoomBtn.setStyleSheet("""
            QPushButton {
                background-color: #E0E0E0;
                border: 1px solid #CCCCCC;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                color: #333333;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #F0C05A;
                color: #333333;
            }
            QPushButton:pressed {
                background-color: #D9A441;
            }
        """)
        main_layout = self.ui.findChild(type(self.createBtn.parent().layout()), "mainLayout")
        if main_layout:
            index = main_layout.indexOf(self.createBtn)
            main_layout.insertWidget(index + 1, self.joinRoomBtn, alignment=Qt.AlignCenter)
        else:
            self.joinRoomBtn.setParent(self)
            self.joinRoomBtn.setGeometry(190, 270, 120, 40)

        # === 綁定事件 ===
        self.createBtn.clicked.connect(self.create_room)
        self.joinRoomBtn.clicked.connect(self.join_existing_room)
        self.joinBtn.clicked.connect(self.join_real_player)
        self.addAiBtn.clicked.connect(self.add_ai_player)
        self.startBtn.clicked.connect(self.start_game)

        # === 初始化狀態 ===
        self.joinBtn.setEnabled(False)
        self.addAiBtn.setEnabled(False)
        self.startBtn.setEnabled(False)

        self.fade_in_widget(self.titleLabel)
        self.setup_button_animations()
        self.open_game_signal.connect(self.open_game_window)

        # === 狀態變數 ===
        self.room_id = None
        self.my_player_id = None
        self.players = []
        self.ws_handler = None
        self.refresh_timer = None  # ✅ 新增：定期刷新

    # =============================================================
    # 動畫效果
    # =============================================================
    def fade_in_widget(self, widget):
        opacity = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(opacity)
        anim = QPropertyAnimation(opacity, b"opacity", self)
        anim.setDuration(1500)
        anim.setStartValue(0)
        anim.setEndValue(1)
        anim.setEasingCurve(QEasingCurve.InOutQuad)
        anim.start()

    def setup_button_animations(self):
        self.animations = {}
        buttons = [self.createBtn, self.joinRoomBtn, self.joinBtn, self.addAiBtn, self.startBtn]
        for btn in buttons:
            anim = QPropertyAnimation(btn, b"geometry", btn)
            self.animations[btn] = anim
            btn.enterEvent = lambda e, b=btn: self.scale_button(b, self.animations[b], 1.05)
            btn.leaveEvent = lambda e, b=btn: self.scale_button(b, self.animations[b], 1.0)

    def scale_button(self, btn, anim, scale):
        geom = btn.property("geometry")
        if not isinstance(geom, QRect):
            geom = btn.geometry()
            btn.setProperty("geometry", geom)
        w, h = geom.width(), geom.height()
        nw, nh = int(w * scale), int(h * scale)
        nx, ny = geom.x() + (w - nw) // 2, geom.y() + (h - nh) // 2
        anim.setStartValue(btn.geometry())
        anim.setEndValue(QRect(nx, ny, nw, nh))
        anim.start()

    # =============================================================
    # 房間邏輯
    # =============================================================
    def create_room(self):
        """建立新房間"""
        try:
            res = requests.post(f"{API_URL}/rooms")
            data = res.json()
            if data.get("status") == "success":
                self.room_id = data["data"]["房間資訊"]["房間ID"]
                self.statusLabel.setText(f"✔ 房間已建立：ID = {self.room_id}\n可加入真人或 AI 玩家")
                self.joinBtn.setEnabled(True)
                self.addAiBtn.setEnabled(True)
                self.startBtn.setEnabled(False)
                self.playersList.clear()
                self.start_auto_refresh()  # ✅ 建立房間後開始自動刷新
            else:
                self.show_error(data.get("message", "建立房間失敗"))
        except Exception as e:
            self.show_error(f"建立房間失敗：{e}")

    def join_existing_room(self):
        """輸入房號加入現有房間"""
        room_id, ok = QInputDialog.getInt(self, "加入房間", "請輸入房間 ID：", 1, 1, 9999)
        if not ok:
            return
        try:
            res = requests.get(f"{API_URL}/rooms/{room_id}")
            data = res.json()
            if data.get("status") != "success":
                self.show_error("房間不存在")
                return
            self.room_id = room_id
            self.statusLabel.setText(f"✔ 已選擇加入房間 ID = {room_id}")
            self.joinBtn.setEnabled(True)
            self.addAiBtn.setEnabled(True)
            self.startBtn.setEnabled(False)
            self.update_players_list(data["data"]["房間資訊"]["玩家資訊列表"])
            self.start_auto_refresh()  # ✅ 加入房間後開始自動刷新
        except Exception as e:
            self.show_error(f"查詢房間失敗：{e}")

    def join_real_player(self):
        """加入真人玩家"""
        if not self.room_id:
            self.show_error("請先建立或選擇房間")
            return

        pid, ok = QInputDialog.getInt(self, "加入真人玩家", "請輸入玩家 ID（正整數）:", 1, 1, 999)
        if not ok:
            return

        try:
            res = requests.post(f"{API_URL}/rooms/{self.room_id}/join/human/{pid}")
            data = res.json()
            if data.get("status") == "success":
                self.my_player_id = pid
                self.statusLabel.setText(f"✔ 玩家 {pid} 加入成功")
                self.update_players_list(data["data"]["房間資訊"]["玩家資訊列表"])
                self.check_start_button()
                self.start_auto_refresh()  # ✅ 玩家加入後也啟動輪詢

                # 建立 WebSocket 監聽
                print(f"🔗 建立 WebSocket：room={self.room_id}, player={self.my_player_id}")
                self.ws_handler = WebSocketHandler(
                    room_id=self.room_id,
                    player_id=self.my_player_id,
                    on_message_callback=self.handle_ws_message
                )
                self.ws_handler.start()
            else:
                self.show_error(data.get("message", "加入失敗"))
        except Exception as e:
            self.show_error(f"加入真人玩家失敗：{e}")

    def add_ai_player(self):
        """加入 AI 玩家"""
        if not self.room_id:
            self.show_error("請先建立或選擇房間")
            return
        try:
            res = requests.post(f"{API_URL}/rooms/{self.room_id}/join/ai")
            data = res.json()
            if data.get("status") == "success":
                self.statusLabel.setText("✔ AI 玩家加入成功")
                self.update_players_list(data["data"]["房間資訊"]["玩家資訊列表"])
                self.check_start_button()
            else:
                self.show_error(data.get("message", "加入 AI 失敗"))
        except Exception as e:
            self.show_error(f"加入 AI 失敗：{e}")

    def start_game(self):
        """由房主按下開始遊戲，只發出啟動請求"""
        if not self.room_id:
            self.show_error("請先建立或選擇房間")
            return
        try:
            room_info = requests.get(f"{API_URL}/rooms/{self.room_id}").json()
            players_info = room_info["data"]["房間資訊"]["玩家資訊列表"]
            if len(players_info) != 4:
                self.show_error("❌ 玩家不足 4 人，無法開始遊戲")
                return

            if not self.my_player_id:
                self.show_error("請先加入房間為真人玩家")
                return

            self.statusLabel.setText("⌛ 檢查 WebSocket 連線狀態中...")

            # ✅ 若還沒建立 WS，現在建立並在 on_open 時送出 /games
            if not self.ws_handler:
                print(f"🔗 建立 WebSocket：room={self.room_id}, player={self.my_player_id}")
                self.ws_handler = WebSocketHandler(
                    room_id=self.room_id,
                    player_id=self.my_player_id,
                    on_message_callback=self.handle_ws_message,
                    on_open_callback=self.on_ws_open_start_game,  # 🟢 新 callback
                )
                self.ws_handler.start()
            else:
                print("🧩 已存在 WebSocketHandler，直接透過 on_ws_open_start_game 啟動")
                self.on_ws_open_start_game()

        except Exception as e:
            self.show_error(f"啟動遊戲失敗：{e}")


    def on_ws_open_start_game(self):
        """🟢 WebSocket 真正連線後才發送 /games"""
        print("🎯 WebSocket 已連線（callback 觸發），準備送出開始遊戲")
        self.statusLabel.setText("🎯 WebSocket 已連線（callback 觸發），送出開始遊戲")
        # 延遲 200ms，確保所有玩家都已連上 WS
        QTimer.singleShot(200, self.safe_post_start_game)


    def safe_post_start_game(self):
        """🟢 實際送出 /games，然後關閉 StartWindow 的 WS"""
        try:
            print(f"🕹 發送 POST /games/{self.room_id}")
            res = requests.post(f"{API_URL}/games/{self.room_id}")
            if res.status_code == 200:
                print("📤 已送出 /games 請求")
                self.statusLabel.setText("✅ 已送出開始遊戲請求，等待伺服器推播...")

            else:
                print(f"⚠️ 開始遊戲回傳異常: {res.status_code}, {res.text}")
                self.show_error(f"開始遊戲失敗: {res.text}")
        except Exception as e:
            self.show_error(f"啟動遊戲失敗：{e}")

    def _delayed_close_ws(self):
        if self.ws_handler and self.ws_handler.ws:
            self.ws_handler.ws.close()
            print("🛑 延遲 1.5 秒關閉 StartWindow 的 WebSocket，避免漏接第一輪『輪到你出牌』")


    # =============================================================
    # WebSocket & 自動刷新邏輯
    # =============================================================
    def start_auto_refresh(self):
        """每秒自動刷新房間資訊"""
        if self.refresh_timer:
            self.refresh_timer.stop()
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_room_info)
        self.refresh_timer.start(1000)
        print("🔁 已啟動房間自動刷新")

    def refresh_room_info(self):
        """定時查詢房間資訊"""
        if not self.room_id:
            return
        try:
            res = requests.get(f"{API_URL}/rooms/{self.room_id}")
            data = res.json()
            if data.get("status") == "success":
                players = data["data"]["房間資訊"]["玩家資訊列表"]
                self.update_players_list(players)
                self.check_start_button()
        except Exception:
            pass

    def handle_ws_message(self, data):
        msg_type = data.get("type")
        print(f"🧭 [StartWindow] 收到 WebSocket 訊息：{msg_type}")

        if msg_type == "遊戲開始":
            print(f"🎬 收到『遊戲開始』推播（房間 {self.room_id}）")
            # 正常開啟遊戲視窗
            self.open_game_signal.emit(data)

        elif msg_type == "輪到你出牌":
            # 🔄 如果還沒開 MahjongWindow，就先暫存這筆推播
            print("📦 [StartWindow] 預存第一筆『輪到你出牌』推播，稍後轉交 MahjongWindow")
            self._pending_message = data


    def open_game_window(self, data):
        """主執行緒安全開啟 MahjongWindow"""
        content = data.get("data", {})
        players_info = content.get("玩家資訊", [])
        print(f"🀄 開啟 MahjongWindow：玩家 {self.my_player_id}")
         # ✅ 關閉自動刷新，避免浪費資源與洗 log
        if hasattr(self, "refresh_timer") and self.refresh_timer:
            if self.refresh_timer.isActive():
                self.refresh_timer.stop()
                print("🛑 已停止房間自動刷新")
            self.refresh_timer = None
        mahjong_window = MahjongWindow(
            room_id=self.room_id,
            player_id=self.my_player_id,
            players=players_info
        )
        mahjong_window.show()
        self.hide()

        # ✅ 如果有預存的「輪到你出牌」推播，轉交給新視窗
        if hasattr(self, "_pending_message"):
            print("📬 [StartWindow] 將預存的『輪到你出牌』轉交給 MahjongWindow")
            mahjong_window.handle_ws_message(self._pending_message)
            del self._pending_message

    # =============================================================
    # 工具函式
    # =============================================================
    def update_players_list(self, players):
        self.players = [p["玩家ID"] for p in players]
        self.playersList.clear()
        for p in players:
            kind = "真人" if p["玩家ID"] > 0 else "AI"
            item = QListWidgetItem(f"{kind} 玩家 - ID: {p['玩家ID']}，座風: {p['自風']}")
            item.setTextAlignment(Qt.AlignCenter)
            self.playersList.addItem(item)

    def check_start_button(self):
        try:
            res = requests.get(f"{API_URL}/rooms/{self.room_id}")
            players = res.json()["data"]["房間資訊"]["玩家資訊列表"]
            self.startBtn.setEnabled(len(players) == 4)
        except Exception:
            self.startBtn.setEnabled(False)

    def show_error(self, msg):
        QMessageBox.critical(self, "錯誤", msg)
        self.statusLabel.setText("❌ " + msg)


# =============================================================
# 主程式
# =============================================================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = StartWindow()
    w.show()
    sys.exit(app.exec())
