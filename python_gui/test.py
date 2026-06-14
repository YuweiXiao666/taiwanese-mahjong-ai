import sys
import requests
import subprocess
import json
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel,
    QVBoxLayout, QHBoxLayout, QMessageBox, QListWidget, QListWidgetItem, QGroupBox,
    QGraphicsDropShadowEffect, QGraphicsOpacityEffect
)
from PySide6.QtGui import QFont, QColor, QPalette
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QRect, QTimer
from PySide6.QtUiTools import QUiLoader

from main import MahjongWindow
from websocket_handler import WebSocketHandler
from ai_bot import AIBot

API_URL = "http://127.0.0.1:8000"

class StartWindow(QWidget):
    def __init__(self):
        super().__init__()

        ui_file = Path(__file__).parent / "start_window.ui"
        if not ui_file.exists():
            print(f"錯誤：無法找到 {ui_file}")
            sys.exit(1)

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

        self.titleLabel = self.ui.findChild(QLabel, "titleLabel")
        self.titleLabel.setText("🀄 麻將世界")
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(5)
        shadow.setColor(QColor(0, 0, 0, 100))
        shadow.setOffset(1, 1)
        self.titleLabel.setGraphicsEffect(shadow)

        self.statusLabel = self.ui.findChild(QLabel, "statusLabel")
        self.playersList = self.ui.findChild(QListWidget, "playersList")

        self.createBtn = self.ui.findChild(QPushButton, "createBtn")
        self.joinBtn = self.ui.findChild(QPushButton, "joinBtn")
        self.addAiBtn = self.ui.findChild(QPushButton, "addAiBtn")
        self.startBtn = self.ui.findChild(QPushButton, "startBtn")

        self.joinBtn.setEnabled(False)
        self.addAiBtn.setEnabled(False)
        self.startBtn.setEnabled(False)

        self.createBtn.clicked.connect(self.create_room)
        self.joinBtn.clicked.connect(self.join_real_player)
        self.addAiBtn.clicked.connect(self.add_ai_player)
        self.startBtn.clicked.connect(self.start_game)

        self.fade_in_widget(self.titleLabel)
        self.setup_button_animations()

        self.room_id = None
        self.real_player_id = 0
        self.players = []

    def fade_in_widget(self, widget):
        opacity_effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(opacity_effect)
        anim = QPropertyAnimation(opacity_effect, b"opacity", self)
        anim.setDuration(1500)
        anim.setStartValue(0)
        anim.setEndValue(1)
        anim.setEasingCurve(QEasingCurve.InOutQuad)
        anim.start()

    def setup_button_animations(self):
        self.animations = {}
        buttons = [self.createBtn, self.joinBtn, self.addAiBtn, self.startBtn]
        for btn in buttons:
            anim = QPropertyAnimation(btn, b"geometry", btn)
            self.animations[btn] = anim
            btn.enterEvent = lambda event, b=btn: self.scale_button(b, self.animations[b], 1.05)
            btn.leaveEvent = lambda event, b=btn: self.scale_button(b, self.animations[b], 1.0)

    def scale_button(self, button, animation, scale):
        orig_geom = button.property("geometry")
        if not isinstance(orig_geom, QRect):
            orig_geom = button.geometry()
            button.setProperty("geometry", orig_geom)
        new_width = int(orig_geom.width() * scale)
        new_height = int(orig_geom.height() * scale)
        new_x = orig_geom.x() + (orig_geom.width() - new_width) // 2
        new_y = orig_geom.y() + (orig_geom.height() - new_height) // 2
        new_geom = QRect(new_x, new_y, new_width, new_height)
        animation.setStartValue(button.geometry())
        animation.setEndValue(new_geom)
        animation.start()

    def create_room(self):
        try:
            response = requests.post(f"{API_URL}/rooms")
            data = response.json()
            if data.get("status") == "success":
                self.room_id = data["data"]["房間資訊"]["房間ID"]
                self.statusLabel.setText(f"✔ 房間已建立：ID = {self.room_id}\n可加入真人或 AI 玩家")
                self.joinBtn.setEnabled(True)
                self.addAiBtn.setEnabled(True)
                self.startBtn.setEnabled(False)
                self.playersList.clear()
            else:
                self.show_error(data.get("message", "未知錯誤"))
        except Exception as e:
            self.show_error(f"建立房間失敗：{e}")

    def join_real_player(self):
        if self.room_id is None:
            self.show_error("請先建立房間")
            return
        try:
            self.real_player_id += 1
            response = requests.post(f"{API_URL}/rooms/{self.room_id}/join/human/{self.real_player_id}")
            data = response.json()
            if data.get("status") == "success":
                self.statusLabel.setText(f"✔ 真人玩家加入成功，ID = {self.real_player_id}")
                players = data["data"]["房間資訊"]["玩家資訊列表"]
                self.update_players_list(players)

    
            else:
                self.show_error(data.get("message", "加入失敗"))
        except Exception as e:
            self.show_error(f"加入真人玩家失敗：{e}")

    def add_ai_player(self):
        if self.room_id is None:
            self.show_error("請先建立房間")
            return
        try:
            # 加入前先抓 AI 清單
            before_ids = set()
            resp = requests.get(f"{API_URL}/rooms/{self.room_id}")
            room_data = resp.json()
            for p in room_data["data"]["房間資訊"]["玩家資訊列表"]:
                pid = p["玩家ID"]
                if pid < 0:
                    before_ids.add(pid)

            response = requests.post(f"{API_URL}/rooms/{self.room_id}/join/ai")
            data = response.json()
            if data.get("status") == "success":
                self.statusLabel.setText("✔ AI 玩家加入成功")
                players_info = data["data"]["房間資訊"]["玩家資訊列表"]
                self.update_players_list(players_info)
                self.check_start_button()

                # 新增 AI Bot
                # after_ids = set(p["玩家ID"] for p in players_info if p["玩家ID"] < 0)
                # new_ai_ids = after_ids - before_ids
                # if not hasattr(self, "ai_bots"):
                #     self.ai_bots = {}
                # for new_ai_id in new_ai_ids:
                #     if new_ai_id not in self.ai_bots:
                #         def start_ai_bot(new_ai_id=new_ai_id):
                #             bot = AIBot(self.room_id, new_ai_id, players_info)
                #             self.ai_bots[new_ai_id] = bot
                #         QTimer.singleShot(0, start_ai_bot)

            else:
                self.show_error(data.get("message", "加入 AI 失敗"))
        except Exception as e:
            self.show_error(f"加入 AI 失敗：{e}")

    def start_game(self):
        if len(self.players) != 4:
            self.show_error("❌ 玩家不足，無法開始遊戲")
            return
        try:
            # 先抓房間資訊，取得玩家清單
            room_info = requests.get(f"{API_URL}/rooms/{self.room_id}").json()
            players_info = room_info["data"]["房間資訊"]["玩家資訊列表"]

            # 建立麻將視窗
            self.mahjong_window = MahjongWindow(
                room_id=self.room_id,
                player_id=self.players[0],   # 真人的 ID
                players=players_info
            )
            self.mahjong_window.show()
            self.hide()

            # ✅ 提早建立 WebSocket 連線
            self.mahjong_window.ws_handler.start()

            # ✅ 延遲一點再送開始遊戲，避免 WS 還沒連上就推播
            from PySide6.QtCore import QTimer
            QTimer.singleShot(
                500,
                lambda: requests.post(f"{API_URL}/games/{self.room_id}")
            )

        except Exception as e:
            self.show_error(f"啟動遊戲失敗：{e}")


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

    def show_error(self, message):
        QMessageBox.critical(self, "錯誤", message)
        self.statusLabel.setText("❌ " + message)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = StartWindow()
    window.show()
    sys.exit(app.exec())























