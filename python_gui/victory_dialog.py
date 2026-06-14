# victory_dialog.py
import requests
from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QHBoxLayout, QWidget
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt
import os
import json

API_URL = "http://127.0.0.1:8000"

# 與 main.py 共用的函式
TILE_DIR = os.path.join(os.path.dirname(__file__), "images", "tiles")

def get_tile_image_filename(tile_name):
    tile_name = tile_name.strip().replace(" ", "")
    if tile_name.endswith("萬"):
        filename = f"{tile_name[:-1]}m.png"
    elif tile_name.endswith("筒"):
        filename = f"{tile_name[:-1]}p.png"
    elif tile_name.endswith("條"):
        filename = f"{tile_name[:-1]}s.png"
    elif tile_name in ["中", "發", "白"]:
        mapping = {"中": "1d", "發": "2d", "白": "3d"}
        filename = f"{mapping[tile_name]}.png"
    elif tile_name in ["東", "南", "西", "北"]:
        mapping = {"東": "1w", "南": "2w", "西": "3w", "北": "4w"}
        filename = f"{mapping[tile_name]}.png"
    elif tile_name.endswith("風"):
        # ✅ 新增支援 1風～4風
        num = tile_name[:-1]
        filename = f"{num}w.png"
    elif tile_name.endswith("元"):
        # ✅ 新增支援 1元～3元
        num = tile_name[:-1]
        filename = f"{num}d.png"
    else:
        return None

    return os.path.join(TILE_DIR, filename)


class VictoryDialog(QDialog):
    def __init__(self, room_id, parent=None):
        super().__init__(parent)
        self.room_id = room_id
        self.setWindowTitle("遊戲結束")
        self.setMinimumSize(600, 400)

        layout = QVBoxLayout(self)

        # 請求後端 API 獲得結束資訊
        try:
            res = requests.get(f"{API_URL}/games/{room_id}/victory")
            data = res.json()
            if data.get("status") != "success":
                layout.addWidget(QLabel("⚠️ 無法取得遊戲結束資訊"))
                return
            victory = data["data"]
            # 🔍 debug 印出檢查
            print("🎲 victory API 回傳:", json.dumps(victory, ensure_ascii=False, indent=2))
        except Exception as e:
            layout.addWidget(QLabel(f"❌ 請求失敗: {e}"))
            return

        # 顯示勝利資訊
        victory_type = victory.get("勝利類型")

        if victory_type == "流局":
            layout.addWidget(QLabel("⚖️ 本局流局"))
            layout.addWidget(QLabel(f"巡數: {victory.get('巡數')}"))
        else:
            layout.addWidget(QLabel(f"玩家 {victory.get('玩家ID')} - 勝利類型: {victory_type}"))
            if victory.get("放槍玩家ID") is not None:
                layout.addWidget(QLabel(f"放槍玩家: {victory['放槍玩家ID']}"))
            layout.addWidget(QLabel(f"胡牌: {victory.get('胡牌的牌')}"))
            layout.addWidget(QLabel(f"台數: {victory.get('台數')}"))

            # 台數表
            if "台數表" in victory:
                layout.addWidget(QLabel("台數表:"))
                for name, value in victory["台數表"].items():
                    layout.addWidget(QLabel(f" - {name}: {value}"))

            # 手牌展示
            layout.addWidget(QLabel("手牌:"))
            hand_widget = self._create_tiles_row(victory.get("手牌", []))
            layout.addWidget(hand_widget)

            # 鳴牌展示
            if victory.get("鳴牌"):
                layout.addWidget(QLabel("鳴牌:"))
                for meld in victory["鳴牌"]:
                    layout.addWidget(self._create_tiles_row(meld))

        # === 新增按鈕：顯示所有玩家手牌 ===
        btn_show_hands = QPushButton("顯示所有玩家手牌")
        btn_show_hands.clicked.connect(self.show_all_hands)
        layout.addWidget(btn_show_hands, alignment=Qt.AlignCenter)


        # 關閉按鈕
        btn_close = QPushButton("關閉")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, alignment=Qt.AlignCenter)
        # 🔑 自動調整大小（方案 A）
        layout.setSizeConstraint(QVBoxLayout.SetMinimumSize)
        self.adjustSize()

    def _create_tiles_row(self, tiles):
        """建立一行牌圖 QLabel"""
        row = QHBoxLayout()
        container = QWidget()
        container.setLayout(row)
        for t in tiles:
            lbl = QLabel()
            lbl.setFixedSize(40, 60)
            filename = get_tile_image_filename(str(t))
            if filename and os.path.exists(filename):
                pix = QPixmap(filename).scaled(40, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                lbl.setPixmap(pix)
            else:
                lbl.setStyleSheet("background:#a33; border:1px solid #fff;")
                lbl.setText(str(t))
                lbl.setAlignment(Qt.AlignCenter)
            row.addWidget(lbl)
        return container
    
    def show_all_hands(self):
        """開新視窗顯示所有玩家手牌"""
        dlg = QDialog(self)
        dlg.setWindowTitle("所有玩家手牌")
        dlg.resize(800, 500)
        dlg.setStyleSheet("background-color: #2f6627; color: white; font-size: 14px;")
        layout = QVBoxLayout(dlg)

        players = getattr(self.parent(), "players", [])
        for p in players:
            pid = p["玩家ID"]
            wind = p.get("自風", "")
            label = QLabel(f"玩家 {pid}（{wind}）")
            label.setStyleSheet("font-weight: bold; color: #FFD700; margin-top: 8px;")
            layout.addWidget(label)

            # 取得該玩家手牌
            try:
                r = requests.get(f"{API_URL}/games/{self.room_id}/players/{pid}")
                d = r.json()
                hand = d.get("data", {}).get("手牌", [])
            except Exception as e:
                hand = []
                print(f"⚠️ 無法取得玩家 {pid} 手牌：{e}")

            # 顯示手牌圖片
            row = QHBoxLayout()
            for t in hand:
                fname = get_tile_image_filename(t)
                lbl = QLabel()
                lbl.setFixedSize(36, 54)
                if fname and os.path.exists(fname):
                    pix = QPixmap(fname).scaled(36, 54, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                    lbl.setPixmap(pix)
                else:
                    lbl.setStyleSheet("background:#a33; border:1px solid #fff; color:white;")
                    lbl.setText(t)
                    lbl.setAlignment(Qt.AlignCenter)
                row.addWidget(lbl)
            layout.addLayout(row)

        close_btn = QPushButton("關閉")
        close_btn.clicked.connect(dlg.accept)
        layout.addWidget(close_btn, alignment=Qt.AlignCenter)

        dlg.exec()

