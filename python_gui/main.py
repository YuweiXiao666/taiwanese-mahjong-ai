import sys
import ast
import os  # 記得加這行
import requests
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QLabel, QWidget, QHBoxLayout,
    QVBoxLayout, QGridLayout, QMessageBox, QSizePolicy, QPushButton
)
from PySide6.QtCore import QMetaObject, Qt, Q_ARG
#from action_dialog import ActionDialog
from PySide6.QtGui import QPixmap, QPainter, QColor
from PySide6.QtCore import Qt
from websocket_handler import WebSocketHandler
API_URL = "http://127.0.0.1:8000"
import json
from PySide6.QtWidgets import QLabel, QMessageBox
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, QSize
import requests
from PySide6.QtCore import QTimer
from functools import partial
from PySide6.QtCore import Signal
from PySide6.QtCore import QMetaObject, Qt
from PySide6.QtCore import Slot
from PySide6.QtGui import QTransform
from PySide6.QtWidgets import QBoxLayout
from victory_dialog import VictoryDialog

# 新增：風位對照表
wind_map = {"東": 0, "南": 1, "西": 2, "北": 3}



# === 麻將牌圖片路徑 ===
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
        num = tile_name[:-1]
        mapping = {"1": "東", "2": "南", "3": "西", "4": "北"}
        name = mapping.get(num)
        return get_tile_image_filename(name) if name else None
    elif tile_name.endswith("元"):
        num = tile_name[:-1]
        mapping = {"1": "中", "2": "發", "3": "白"}
        name = mapping.get(num)
        return get_tile_image_filename(name) if name else None
    else:
        print(f"⚠️ 無法辨識的 tile_name: {tile_name}")
        return None

    # ✅ 回傳完整路徑
    return os.path.join(TILE_DIR, filename)


def get_ordered_players(players, my_player_id):
    """
    傳入 players 清單和本人 player_id，
    回傳依照「本人為下方(0)、下家為右方(1)、對家為上方(2)、上家為左方(3)」排序的玩家列表。
    """
    my_player = next((p for p in players if isinstance(p, dict) and p.get("玩家ID") == my_player_id), None)
    if not my_player:
        print(f"⚠️ 找不到 ID = {my_player_id} 的玩家，回傳原始 players")
        return [p for p in players if isinstance(p, dict)]

    my_wind = wind_map.get(my_player.get("自風"), -1)
    if my_wind == -1:
        print("⚠️ 無效的自風：", my_player.get("自風"))
        return [p for p in players if isinstance(p, dict)]

    # 根據風位排序
    sorted_players = sorted(
        [p for p in players if isinstance(p, dict)],
        key=lambda x: wind_map.get(x.get("自風"), -1)
    )

    ordered = [None] * 4
    for p in sorted_players:
        p_wind = wind_map.get(p.get("自風"), -1)
        if p_wind == -1:
            print("⚠️ 玩家風位錯誤：", p)
            continue
        relative_pos = (p_wind - my_wind) % 4
        ordered[relative_pos] = p

    # 回傳去除 None 的結果（最多 4 人）
    return [p for p in ordered if p is not None]



class HoverableTile(QLabel):
    def __init__(self, tile_name, main_window, parent_layout, parent=None):
        super().__init__(parent)
        self.main_window = main_window
        self.parent_layout = parent_layout
        self.tile_name = tile_name

        w, h = 40, 60   # 預設牌面大小
        self.setFixedSize(w, h + 6)  # ✅ 高度多留一點，避免上下被吃掉
        self.setAttribute(Qt.WA_Hover)

        filename = get_tile_image_filename(tile_name)
        if filename and os.path.exists(filename):
            pixmap = QPixmap(filename)
            if not pixmap.isNull():
                # ✅ 僅縮到「不超過」框架，不裁切
                pixmap = pixmap.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.setPixmap(pixmap)
                self.setAlignment(Qt.AlignCenter)  # ✅ 圖片置中，保證上下留白
                self.setStyleSheet("background-color: transparent; margin: 0 2px;")
            else:
                self.setStyleSheet("background-color: red; border: 1px solid white;")
        else:
            print(f"⚠️ 找不到圖片：{filename}")
            self.setStyleSheet("background-color: red; border: 1px solid white;")
            
    def enterEvent(self, event):
        self.move(self.x(), self.y() - 10)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.move(self.x(), self.y() + 10)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.main_window.has_played_this_turn:
                print("⛔ 嘗試重複出牌，忽略")
                return

            try:
                payload = {
                    "玩家ID": self.main_window.player_id,
                    "動作": "出",
                    "牌": self.tile_name
                }
                print(f"📤 出牌 payload = {json.dumps(payload, ensure_ascii=False)}")

                response = requests.post(f"{API_URL}/games/{self.main_window.room_id}/action", json=payload)
                data = response.json()

                if data.get("status") == "success":
                    self.setParent(None)
                    self.deleteLater()
                    print(f"🀄 你出了：{self.tile_name}")

                    # ✅ 出牌後立即鎖定
                    self.main_window.has_played_this_turn = True
                    self.main_window.refresh_hand_signal.emit(self.main_window.last_valid_hand)


                    # ✅ 立即補進棄牌區（保險）
                    #self.main_window.add_discard_tile(self.main_window.player_id, self.tile_name)

                    # 🔄 強制補抓 /games/{room_id} 狀態 + 推進 AI
                    try:
                        res = requests.get(f"{API_URL}/games/{self.main_window.room_id}")
                        if res.status_code == 200:
                            game_data = res.json().get("data", {})
                            self.main_window.update_round_info(game_data)
                            self.main_window.maybe_ai_play()
                    except Exception as e:
                        print(f"⚠️ 無法更新遊戲狀態：{e}")
                else:
                    print("❌ 出牌失敗回傳內容：", data)
                    QMessageBox.warning(self.main_window, "出牌失敗", data.get("message", "未知錯誤"))

            except Exception as e:
                QMessageBox.critical(self.main_window, "錯誤", f"出牌失敗：{e}")

        super().mousePressEvent(event)
        

    
    def set_enabled(self, can_discard: bool):
        """
        控制手牌是否可出牌：
        - True：正常顯示，可點擊
        - False：變灰階、半透明，不可點擊
        """
        if can_discard:
            self.setEnabled(True)
            self.setStyleSheet("background-color: transparent; margin: 0 2px;")
            self.setGraphicsEffect(None)
        else:
            self.setEnabled(False)
            from PySide6.QtWidgets import QGraphicsColorizeEffect
            from PySide6.QtGui import QColor

            gray_effect = QGraphicsColorizeEffect(self)
            gray_effect.setColor(QColor("gray"))
            gray_effect.setStrength(0.8)  # 強度 0~1
            self.setGraphicsEffect(gray_effect)








        




class MahjongWindow(QMainWindow):
    discard_signal = Signal(int, str)  # player_id, tile_name
    show_meld_signal = Signal()
    hand_update_signal = Signal(list)  # 新增：跨執行緒更新手牌
    show_meld_ui_signal = Signal(int, list)  # player_id, tiles
    update_round_info_signal = Signal(dict)
    add_exposed_meld_signal = Signal(int, list)
    prompt_discard_signal = Signal(list)
    show_meld_dialog_signal = Signal(object)
    prompt_kong_signal = Signal(dict)
    load_game_info_signal = Signal()
    refresh_hand_signal = Signal(list)
    add_exposed_meld_signal = Signal(int, list)
    remove_discard_signal = Signal(int, str)
    show_victory_dialog_signal = Signal()

    def __init__(self, room_id, player_id, players=None):
        super().__init__()
        self.room_id = room_id
        self.player_id = player_id
        self.players = players or []
        self.setWindowTitle(f"麻將遊戲 - 房間 {self.room_id}")
        self.setGeometry(100, 100, 1180, 660)
        self.setMinimumSize(1180, 660)
        self.setStyleSheet("background-color: #2f6627;")
        

        self.played_tiles = []
        #self.player_id = 1
        # 新增：依本人玩家風位，重新排序 players（依下→右→上→左）
        self.ordered_players = get_ordered_players(self.players, self.player_id)
        print("玩家顯示順序(下→右→上→左)：", [(p["玩家ID"], wind_map.get(p["自風"], -1)) for p in self.ordered_players])
        # 去重檢查
        self.exposed_melds = {p["玩家ID"]: [] for p in self.ordered_players}
        # 已翻開進度
        self.meld_index = {p["玩家ID"]: 0 for p in self.ordered_players}


        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.grid = QGridLayout(self.central_widget)
        self.grid.setContentsMargins(0, 0, 0, 0)

        self.grid.setRowStretch(0, 1)
        self.grid.setRowStretch(1, 2)
        self.grid.setRowStretch(2, 3)
        self.grid.setColumnStretch(0, 1)
        self.grid.setColumnStretch(1, 1)
        self.grid.setColumnStretch(2, 1)

        self.setup_center_area()
        self.setup_melds_panel()  # ← 新增：左下角副露面板
        self.setup_players()
        # ✅ 新增：右上角顯示剩餘牌數
        self.remaining_tiles_label = QLabel("剩餘牌數：--")
        # === 剩餘牌數邏輯 ===
        self.remaining_tile_count = 136  # 台麻（無花）起始總數
        self.remaining_tiles_label.setStyleSheet("""
            color: white;
            font-size: 14px;
            font-weight: bold;
            background-color: rgba(0,0,0,0.4);
            border: 1px solid white;
            border-radius: 6px;
            padding: 4px 8px;
        """)
        self.remaining_tiles_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.grid.addWidget(self.remaining_tiles_label, 0, 2, alignment=Qt.AlignTop | Qt.AlignRight)

        self.player_layout_map = {}
        discard_layouts_order = [
            self.bottomDiscardGridLayout,
            self.rightDiscardGridLayout,
            self.topDiscardGridLayout,
            self.leftDiscardGridLayout
        ]

        for i, player in enumerate(self.ordered_players):
            pid = player["玩家ID"]
            if i < len(discard_layouts_order):
                self.player_layout_map[pid] = discard_layouts_order[i]



        #    1: self.bottomDiscardLayout,
         #   -1: self.rightDiscardLayout,
          #  -2: self.topDiscardLayout,
           # -3: self.leftDiscardLayout
        #}

        #self.load_game_info()
        # 啟動 WebSocket 監聽
        self.ws_handler = WebSocketHandler(
            room_id=self.room_id,
            player_id=self.player_id,              # ✅ 傳入 player_id 才不會 403
            on_message_callback=self.handle_ws_message,
            on_open_callback=self.load_game_info
        )
        self.ws_handler.start()
        # ✅ 若後端推太慢，也在 1 秒後補抓一次狀態
        QTimer.singleShot(1000, self.load_game_info)

        print("📦 玩家清單（players）如下：")
        print(self.players)
        print("👤 我的 ID：", self.player_id)
        self.players = players  # 從 start_game() 傳入的順序是正確的（莊家在 index 0）
        self.my_id = player_id  # 這個是你本人，應是 self.players[0]['player_id'] 如果你是莊家
        self.has_played_this_turn = True  # 預設不可出牌，等 update_round_info 判斷輪到你時再放行
        self.latest_discard = None
        self.discard_signal.connect(self._handle_discard)
        self.show_meld_signal.connect(self.show_meld_dialog)
        self.hand_update_signal.connect(self.refresh_hand_tiles)  # 新增
        # 副露區（自己的）
        self.bottom_meld_layout = QHBoxLayout()
        self.bottom_meld_layout.setSpacing(0)
        self.bottom_meld_layout.setContentsMargins(0, 0, 0, 0)
        self.show_meld_ui_signal.connect(self._add_exposed_meld_ui)
        self.last_discard_player = None  # 記錄最後出牌的玩家ID
        self.last_discard_tile = None
        self.update_round_info_signal.connect(self.update_round_info)
        self.prompt_discard_signal.connect(self.prompt_discard)
        self.show_meld_dialog_signal.connect(self.show_meld_dialog)
        self.prompt_kong_signal.connect(self.prompt_kong)
        self.load_game_info_signal.connect(self.load_game_info)
        self.refresh_hand_signal.connect(self.refresh_hand_tiles)
        self.add_exposed_meld_signal.connect(self.add_exposed_meld)
        self.remove_discard_signal.connect(self.remove_tile_from_discard)
        self.show_victory_dialog_signal.connect(self.show_victory_dialog)




        
   
    def handle_ws_message(self, data):
        print(f"🧭 收到 WebSocket 訊息：{json.dumps(data, ensure_ascii=False)}")
        msg_type = data.get("type")
        content = data.get("data", {}) or {}

        # === 1) 遊戲開始 ===
        if msg_type == "遊戲開始":
            try:
                self.update_round_info_signal.emit({
                    "場風": content.get("場風"),
                    "巡數": content.get("巡數"),
                    "目前玩家": content.get("目前玩家"),
                })

                # ✅ 畫出既有副露（只畫自己，因為是完整初始化）
                me = next((p for p in content.get("玩家資訊", []) if p.get("玩家ID") == self.player_id), None)
                if me and isinstance(me.get("鳴牌"), list):
                    for meld in me["鳴牌"]:
                        if isinstance(meld, list) and meld:
                            self.add_exposed_meld_signal.emit(self.player_id, meld)

                # ✅ 載入完整資訊
                self.load_game_info_signal.emit()

                # ✅ 主動抓自己的手牌
                try:
                    response = requests.get(f"{API_URL}/games/{self.room_id}/players/{self.player_id}")
                    d = response.json()
                    if d.get("status") == "success":
                        hand = d["data"].get("手牌") or d["data"].get("hand")
                        if hand:
                            self.refresh_hand_signal.emit(hand)
                            self.last_valid_hand = hand[:]
                except Exception as e:
                    print(f"⚠️ 遊戲開始抓手牌失敗：{e}")

            except Exception as e:
                print(f"❌ 遊戲開始處理失敗：{e}")
            return

        # === 2) 輪到你出牌 ===
        if msg_type == "輪到你出牌":
            print(f"📡 輪到你出牌推播：msg={data}")
            # === 若此推播內包含摸牌動作（普通摸牌）===
            done_actions = content.get("已執行動作") or []
            for act in done_actions:
                if act.get("動作") == "摸牌":
                    if hasattr(self, "remaining_tile_count"):
                        self.remaining_tile_count = max(0, self.remaining_tile_count - 1)
                        self.remaining_tiles_label.setText(f"剩餘牌數： {self.remaining_tile_count}")
                        print(f"📉 玩家 {content.get('玩家ID')} 摸牌 → 剩餘牌數減 1 = {self.remaining_tile_count}")
            if content.get("玩家ID") != self.player_id:
                return
            exec_opts = content.get("可執行動作") or {}
            can_actions = exec_opts.get("可選動作") or []
            options = exec_opts.get("選項") or {}
            print(f"🧩 後端提供的可行動: {can_actions}, 槓選項: {options.get('槓')}")

            self.has_played_this_turn = False

             # 🔑 強制刷新手牌，解除灰階
            try:
                r = requests.get(f"{API_URL}/games/{self.room_id}/players/{self.player_id}")
                d = r.json()
                if d.get("status") == "success":
                    hand = d["data"].get("手牌") or d["data"].get("hand")
                    if hand:
                        self.refresh_hand_signal.emit(hand)
            except Exception as e:
                print(f"⚠️ 輪到我出牌時刷新手牌失敗：{e}")
            if "槓" in can_actions:
                self.prompt_kong_signal.emit(options)
            elif "出" in can_actions:
                discard_opts = options.get("出", [])
                print(f"🀄 等待玩家 {self.player_id} 選擇出牌：{discard_opts}")
                self.prompt_discard_signal.emit(discard_opts)
            else:
                self.has_played_this_turn = True

            self.update_round_info_signal.emit({
                "場風": None,
                "巡數": None,
                "目前玩家": {"玩家ID": content.get("玩家ID")}
            })
            return

        # === 3) 輪到下一位玩家 ===
        if msg_type == "輪到下一位玩家":
            # === 若是下一位玩家摸牌 ===
            done_actions = content.get("已執行動作") or []
            for act in done_actions:
                if act.get("動作") == "摸牌":
                    pid = content.get("玩家ID")
                    self.remaining_tile_count = max(0, self.remaining_tile_count - 1)
                    who = "自己" if pid == self.player_id else f"玩家 {pid}"
                    self.remaining_tiles_label.setText(f"剩餘牌數： {self.remaining_tile_count}")
                    print(f"📉 {who} 摸牌 → 剩餘牌數減 1 = {self.remaining_tile_count}")

            self.has_played_this_turn = True
            self.update_round_info_signal.emit({
                "場風": None,
                "巡數": None,
                "目前玩家": {"玩家ID": content.get("玩家ID")}
            })
            return

        # === 4) 取得玩家動作結果 ===
        if msg_type == "取得玩家動作結果":
            pid = content.get("玩家ID")
            done_actions = content.get("已執行動作") or []
            # === 檢查是否有摸牌動作（例如槓後補牌） ===
            for act in done_actions:
                if act.get("動作") == "摸牌":
                    if hasattr(self, "remaining_tile_count"):
                        self.remaining_tile_count = max(0, self.remaining_tile_count - 1)
                        self.remaining_tiles_label.setText(f"剩餘牌數： {self.remaining_tile_count}")
                        print(f"📉 玩家 {pid} 摸牌 → 剩餘牌數減 1 = {self.remaining_tile_count}")
            exec_opts = content.get("可執行動作") or {}
            can_actions = exec_opts.get("可選動作") or []
            options = exec_opts.get("選項") or {}

            print("🛰 [取得玩家動作結果] 原始資料：", content)

            # === (A) 處理已執行動作 ===
            for item in done_actions:
                act = item.get("動作")
                tile = item.get("牌")
                if isinstance(tile, str):
                    tile = tile.strip().replace(" ", "")

                if act == "出牌" and tile:
                    self.last_discard_player = pid
                    self.last_discard_tile = tile
                    self.discard_signal.emit(pid, tile)

                    # ✅ 如果是我自己出的牌，標記 just_played
                    if pid == self.player_id:
                        # 🀄 自己鳴牌 → 立刻允許出牌
                        self.has_played_this_turn = False
                        print("✅ 自己鳴牌後解鎖出牌")

                elif act in ["吃牌", "碰牌"]:
                    tiles = item.get("牌") or []
                    if isinstance(tiles, str):
                        if act == "碰牌":
                            tiles = [tiles] * 3
                        else:
                            tiles = [tiles]
                    if tiles:
                        self.add_exposed_meld_signal.emit(pid, tiles)

                    self.update_round_info_signal.emit({
                        "場風": None,
                        "巡數": content.get("巡數"),
                        "目前玩家": {"玩家ID": pid}
                    })
                    # ✅ 新增：讓所有家吃/碰時自動移除那張被鳴的棄牌
                    if hasattr(self, "last_discard_tile") and hasattr(self, "last_discard_player"):
                        from_pid = self.last_discard_player
                        from_tile = self.last_discard_tile
                        # 避免重複刪除或誤刪
                        if from_tile and from_pid is not None and from_pid != pid:
                            print(f"🗑 自動移除被鳴的棄牌：{from_tile}（來自玩家 {from_pid}）")
                            self.remove_discard_signal.emit(from_pid, from_tile)

                elif act == "槓牌":
                    tiles = item.get("牌")
                    if tiles is None:
                        # 暗槓
                        if pid == self.player_id:
                            print(f"🔒 玩家 {pid} 暗槓 → 自己翻開灰牌")
                            self.add_exposed_meld_signal.emit(pid, ["暗槓"] * 4)
                        else:
                            print(f"🔒 玩家 {pid} 暗槓 → 保持背面")
                            self.add_exposed_meld_signal.emit(pid, ["背面"] * 4)
                    else:
                        # 明槓 / 加槓
                        if isinstance(tiles, str):
                            tiles = [tiles] * 4
                        elif isinstance(tiles, list):
                            tiles = list(tiles)
                        print(f"✅ 玩家 {pid} 明槓：{tiles}")
                        self.add_exposed_meld_signal.emit(pid, tiles)
                        # ✅ 新增：如果是明槓（吃別人棄牌），自動移除來源棄牌
                        if hasattr(self, "last_discard_tile") and hasattr(self, "last_discard_player"):
                            from_pid = self.last_discard_player
                            from_tile = self.last_discard_tile
                            # 只有當槓的那張是別人丟的才移除
                            if from_tile in tiles and from_pid != pid:
                                print(f"🗑 自動移除被槓的棄牌：{from_tile}（來自玩家 {from_pid}）")
                                self.remove_discard_signal.emit(from_pid, from_tile)

                    # 🔑 槓之後換該玩家繼續出牌
                    self.update_round_info_signal.emit({
                        "場風": None,
                        "巡數": content.get("巡數"),
                        "目前玩家": {"玩家ID": pid}
                    })
                elif act == "過":
                    if pid == self.player_id:
                        print("✅ 我選擇了『過』 → 解除灰階")
                        self.has_played_this_turn = False

                        # 重新刷新手牌，避免 UI 停留在灰階
                        try:
                            r2 = requests.get(f"{API_URL}/games/{self.room_id}/players/{self.player_id}")
                            d2 = r2.json()
                            if d2.get("status") == "success":
                                hand = d2["data"].get("手牌") or d2["data"].get("hand")
                                if hand is not None:
                                    self.refresh_hand_signal.emit(hand)
                        except Exception as e:
                            print(f"⚠️ 『過』後刷新手牌失敗：{e}")

            # === (B) 如果「我」有可執行動作 ===
            if can_actions:
                # ✅ 把後端的選項完整存起來（包含出牌）
                self.pending_meld_options = options or {}
                self.last_can_actions = can_actions

                # 🔑 修正：如果後端沒給碰/槓，自己補上
                if "碰" in can_actions and "碰" not in self.pending_meld_options:
                    if self.last_discard_tile:
                        self.pending_meld_options["碰"] = [[self.last_discard_tile] * 3]
                if "槓" in can_actions and "槓" not in self.pending_meld_options:
                    if self.last_discard_tile:
                        self.pending_meld_options["槓"] = [[self.last_discard_tile] * 4]

                # 🎯 如果只剩出牌 → 直接解鎖出牌
                if can_actions == ["出"] or (len(can_actions) == 1 and "出" in can_actions):
                    print("🎯 輪到我出牌（鳴牌後）")
                    discard_opts = self.pending_meld_options.get("出", [])
                    print(f"🀄 出牌選項：{discard_opts}")
                    self.prompt_discard_signal.emit(discard_opts)
                    self.has_played_this_turn = False
                else:
                    print("🎯 輪到我選鳴牌動作:", can_actions)
                    self.is_awaiting_action_dialog = True
                    self.show_meld_dialog_signal.emit(can_actions)

            # === (C) 刷新手牌 ===
            try:
                r2 = requests.get(f"{API_URL}/games/{self.room_id}/players/{self.player_id}")
                d2 = r2.json()
                if d2.get("status") == "success":
                    hand = d2["data"].get("手牌") or d2["data"].get("hand")
                    if hand is not None:
                        self.refresh_hand_signal.emit(hand)
            except Exception as e:
                print(f"⚠️ 動作結果後刷新手牌失敗：{e}")

            # === (D) 刷新大盤資訊 ===
            try:
                res = requests.get(f"{API_URL}/games/{self.room_id}")
                if res.status_code == 200:
                    game_data = res.json().get("data", {})
                    self.update_round_info_signal.emit(game_data)
            except Exception as e:
                print(f"⚠️ 廣播後無法更新遊戲狀態：{e}")
            return
        # === 5) 遊戲結束 ===
        if msg_type == "遊戲結束":
            pid = content.get("玩家ID")
            done_actions = content.get("已執行動作") or []
            can_actions = (content.get("可執行動作") or {}).get("可選動作") or []
            options = (content.get("可執行動作") or {}).get("選項") or {}

            for item in done_actions:
                act = item.get("動作")
                tiles = item.get("牌")
                if act in ["吃牌", "碰牌", "槓牌"] and tiles:
                    if isinstance(tiles, str):
                        if act == "碰牌":
                            tiles = [tiles] * 3
                        elif act == "槓牌":
                            tiles = [tiles] * 4
                        else:
                            tiles = [tiles]
                    self.add_exposed_meld_signal.emit(pid, tiles)
                    print(f"🎯 [遊戲結束補畫鳴牌] 玩家 {pid} {act}：{tiles}")
                    # 🔑 鳴牌成功 → 把當前玩家改成鳴牌的人
                    self.update_round_info_signal.emit({
                        "場風": None,
                        "巡數": content.get("巡數"),
                        "目前玩家": {"玩家ID": pid}
                    })

            # 🔑 如果其實還能出牌，視同動作結果
            if can_actions:
                if can_actions == ["出"]:
                    discard_opts = options.get("出", [])
                    self.prompt_discard_signal.emit(discard_opts)
                    self.has_played_this_turn = False
                    self.is_awaiting_action_dialog = False   # ✅ 關掉鳴牌面板
                    print("✅ 遊戲結束訊息其實是鳴牌後出牌 → 解鎖出牌")
                else:
                    print("⚠️ 遊戲結束訊息內有可行動，但不是單純出牌:", can_actions)
            
            self.show_victory_dialog_signal.emit()



            return


    @Slot()
    def show_victory_dialog(self):
        dlg = VictoryDialog(self.room_id, self)
        dlg.exec()

    def sort_hand(self, hand):
        """
        台灣 16 張麻將常見手牌排序（無花牌）：
        萬 → 筒 → 條 → 風(東南西北) → 三元(中發白)
        """
        suit_order = {"萬": 0, "筒": 1, "條": 2, "風": 3, "元": 4}
        wind_order = {"東": 1, "南": 2, "西": 3, "北": 4}
        dragon_order = {"中": 1, "發": 2, "白": 3}

        def sort_key(tile):
            tile = str(tile).strip()

            # 🀀 風牌
            if tile in wind_order:
                return (suit_order["風"], wind_order[tile])

            # 🀄 三元牌
            if tile in dragon_order:
                return (suit_order["元"], dragon_order[tile])

            # 一般數字牌（萬、筒、條）
            for suit, idx in suit_order.items():
                if tile.endswith(suit):
                    num = tile[:-1]
                    try:
                        return (idx, int(num))
                    except ValueError:
                        return (idx, 0)

            # 例外狀況放最後
            return (99, tile)

        return sorted(hand, key=sort_key)


    @Slot(list)
    def refresh_hand_tiles(self, hand):
        hand = self.sort_hand(hand)  # ✅ 先排序
        print(f"🔁 更新手牌顯示：{hand}")
        layout = getattr(self, "player1_layout", None)
        if layout is None:
            print("⚠️ 找不到 player1_layout")
            return

        # 清空舊的
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        # 依後端回傳的「手牌數量」決定總格子數
        expected_slots = max(len(hand), self.get_expected_hand_size())
        missing = expected_slots - len(hand)

        # 🔑 先補「missing」個透明 placeholder → 模擬從最左邊先少牌
        for _ in range(missing):
            placeholder = QLabel()
            placeholder.setFixedSize(40, 60)
            placeholder.setStyleSheet("background-color: rgba(0, 0, 0, 0);")
            layout.addWidget(placeholder)

        can_discard = not self.has_played_this_turn
        
        # 再畫真正的手牌（照原本順序，左到右）
        for tile_name in hand:
            tile = HoverableTile(tile_name, self, layout)
            tile.set_enabled(can_discard)   # ✅ 新增
            layout.addWidget(tile)

        self.central_widget.update()
        self.central_widget.repaint()
        self.update()
        self.repaint()






    def prompt_discard(self, options):
        # options: list[str]（可出的牌）— 來自 ws.md 的 「選項.出」
        if not options:
            print("⚠️ 本輪可出牌列表為空")
            return
        self.has_played_this_turn = False

        # AI 自動出
        if self.player_id < 0:
            tile = options[0]
            payload = {
                "玩家ID": self.player_id,
                "動作": "出",
                "牌": tile
            }
            self.send_payload(payload)
            return

        # 真人：不自動出，等點擊 HoverableTile 出牌
        print(f"🀄 等待玩家 {self.player_id} 選擇出牌：{options}")






    @Slot(list)
    def show_meld_dialog(self, can_actions):
        """
        （改版）不彈窗：在手牌上方顯示按鈕。
        沿用你現有變數：self.pending_meld_options、self.last_can_actions、self.last_discard_tile/last_discard_player
        """
        print("🪟(改為面板) show_meld_dialog ✅ 可用動作:", can_actions)

        # 若後端沒給選項，沿用你之前的容錯補齊
        if not getattr(self, "pending_meld_options", None) and hasattr(self, "last_discard_tile"):
            fake_opts = {}
            if getattr(self, "last_discard_tile", None):
                if "碰" in (getattr(self, "last_can_actions", []) or []):
                    fake_opts["碰"] = [[self.last_discard_tile] * 3]
                if "槓" in (getattr(self, "last_can_actions", []) or []):
                    fake_opts["槓"] = [[self.last_discard_tile] * 4]
            if fake_opts:
                print(f"⚠️ 後端未提供選項，前端自動補上: {fake_opts}")
                self.pending_meld_options = fake_opts

        # 記錄可行動與選項，交給面板渲染
        self.last_can_actions = can_actions or list((self.pending_meld_options or {}).keys()) + ["過"]
        self.show_action_buttons(self.last_can_actions, self.pending_meld_options or {})





    def remove_tile_from_discard(self, player_id, tile):
        layout = self.get_discard_layout_by_player_id(player_id)
        if not layout:
            print(f"⚠️ 找不到玩家 {player_id} 的棄牌區")
            return

        if not hasattr(layout, "discard_tiles"):
            layout.discard_tiles = []

        for i in reversed(range(layout.count())):
            item = layout.itemAt(i)
            if not item:
                continue
            widget = item.widget()
            if hasattr(widget, "tile_name") and widget.tile_name == tile:
                layout.removeWidget(widget)
                widget.deleteLater()
                print(f"🗑 已從玩家 {player_id} 棄牌區移除 {tile}")
                # ✅ 從 list 同步移除
                try:
                    layout.discard_tiles.remove(widget)
                except ValueError:
                    pass
                break








    def prompt_kong(self, options_map):
        """
        （改版）不彈窗：在手牌上方顯示 槓/過。
        行為完全沿用你原本邏輯：不槓要呼叫 prompt_discard_signal 出牌；必要時主動刷新手牌。
        """
        kong_list = (options_map or {}).get("槓", [])
        discard_opts = (options_map or {}).get("出", [])

        # 將 ["1條","1萬"] 這種格式標準化（每個元素變一組），方便統一處理
        if kong_list and all(isinstance(x, str) for x in kong_list):
            kong_list = [[x] for x in kong_list]

        # 沒有槓 → 直接走出牌
        if not kong_list:
            self.clear_action_bar()
            self.prompt_discard_signal.emit(discard_opts)
            return

        # 渲染按鈕：槓 / 過
        self.clear_action_bar()

        # 槓
        btn_kong = QPushButton("槓")
        def do_kong():
            # 多組就顯示第二層；一組就直接送
            if len(kong_list) == 1:
                self.send_action("槓", kong_list[0])
                self.clear_action_bar()
            else:
                # 在面板上顯示可槓組合
                self.show_meld_set_buttons("槓", kong_list, fallback_options=options_map)
        btn_kong.clicked.connect(do_kong)
        self.action_bar_layout.addWidget(btn_kong)

        # 過
        btn_pass = QPushButton("過")
        def do_pass():
            # 與你原本一致：不槓→進入出牌；並主動刷新手牌一次
            self.clear_action_bar()
            self.prompt_discard_signal.emit(discard_opts)
            try:
                r2 = requests.get(f"{API_URL}/games/{self.room_id}/players/{self.player_id}")
                d2 = r2.json()
                if d2.get("status") == "success":
                    hand = d2["data"].get("手牌") or d2["data"].get("hand")
                    if hand is not None:
                        self.refresh_hand_signal.emit(hand)
            except Exception as e:
                print(f"⚠️ 不槓後刷新手牌失敗：{e}")
        btn_pass.clicked.connect(do_pass)
        self.action_bar_layout.addWidget(btn_pass)

        self.action_bar_container.setVisible(True)






    def send_action(self, action_type, tiles=None, from_tile=None, from_player_id=None):
        """
        依 API 規格送出：
        - 出：牌為單張字串
        - 吃：牌為 list（三張）
        - 碰/槓/胡/過：不帶牌
        - from_tile, from_player_id：用於吃/碰/槓後移除來源玩家的棄牌
        """
        payload = {
            "玩家ID": self.player_id,
            "動作": action_type
        }

        # === 出 ===
        if action_type == "出":
            if not tiles or isinstance(tiles, list):
                print(f"⚠️ 出牌動作缺少單張字串，取消送出")
                return
            payload["牌"] = tiles

        # === 吃 ===
        elif action_type == "吃":
            if not isinstance(tiles, list) or len(tiles) != 3:
                print(f"⚠️ 吃牌動作需要三張牌組合，取消送出")
                return
            payload["牌"] = tiles

        # === 槓 ===
        elif action_type == "槓":
            if isinstance(tiles, list) and len(tiles) == 4:
                # 明槓 / 碰槓 → 不帶牌
                pass
            elif isinstance(tiles, list) and len(tiles) == 1:
                # 加槓 → 帶單張
                payload["牌"] = tiles[0]
            elif isinstance(tiles, str):
                # 暗槓 → 帶單張
                payload["牌"] = tiles

        # === 碰 / 胡 / 過 ===
        elif action_type in ("碰", "胡", "過"):
            pass  # 不帶牌


        # === 其他動作（碰、槓、胡、過）→ 不帶牌 ===
        # API 明確規定不能有 "牌" 欄位
        # 所以這裡不用加任何東西

        print(f"📤 POST 動作：{json.dumps(payload, ensure_ascii=False)}")
        try:
            res = requests.post(f"{API_URL}/games/{self.room_id}/action", json=payload)
            if res.status_code == 200:
                print(f"✅ 動作送出成功：{action_type}")


                
                # ❌ 從來源玩家的棄牌區移除那張牌（僅吃 / 碰 / 槓）
                if action_type in ("吃", "碰", "槓") and from_tile and from_player_id is not None:
                    self.remove_tile_from_discard(from_player_id, from_tile)



            else:
                print(f"❌ 動作送出失敗：{res.status_code} {res.text}")
                QMessageBox.warning(self, "動作失敗", f"{action_type} 失敗：{res.text}")
        except Exception as e:
            print(f"❌ 發送動作失敗：{e}")
            QMessageBox.critical(self, "錯誤", f"發送失敗：{e}")





    def send_payload(self, payload):
            try:
                res = requests.post(f"{API_URL}/games/{self.room_id}/action", json=payload)
                if res.status_code == 200:
                    print("✅ 動作送出成功")
                else:
                    print(f"❌ 動作送出失敗：{res.text}")
            except Exception as e:
                print(f"❌ 發送失敗：{e}")
 




    def get_player_by_wind(self, wind):
        return next((p for p in self.players if wind_map.get(p["自風"], -1) == wind), None)

    
    def maybe_ai_play(self):
#     try:
#         # 取得所有玩家與目前出牌者資訊
#         res = requests.get(f"{API_URL}/games/{self.room_id}")
#         game_data = res.json()
#         if game_data.get("status") != "success":
#             print("❌ 無法取得遊戲資料")
#             return
#
#         all_players = game_data["data"]["玩家資訊"]
#         current_player_id = game_data["data"]["目前玩家"]["玩家ID"]
#
#         # 遍歷 AI 玩家，找到該輪輪到的 AI
#         for player in all_players:
#             player_id = player["玩家ID"]
#             if player_id >= 0:
#                 continue  # 跳過真人
#
#             if player_id != current_player_id:
#                 continue  # 尚未輪到該 AI
#
#             hand = player.get("手牌") or player.get("hand", [])
#             if not hand:
#                 print(f"❌ AI {player_id} 手牌為空")
#                 continue
#
#             tile = hand[0]
#             payload = {
#                 "玩家ID": player_id,
#                 "動作": "出",
#                 "牌": tile
#             }
#
#             print(f"🀄 AI {player_id} 出牌：{tile}")
#             res = requests.post(f"{API_URL}/games/{self.room_id}/action", json=payload)
#             if res.status_code == 200:
#                 print("✅ AI 出牌成功")
#             else:
#                 print("❌ AI 出牌失敗")
#             return  # 一次只出一張
#
#     except Exception as e:
#         print(f"❌ AI 出牌失敗：{e}")
        pass



                

    


    def add_discard_tile(self, player_id, tile_name):
        print(f"🔔 add_discard_tile() 被呼叫：player_id = {player_id}, tile = {tile_name}")
        self.discard_signal.emit(player_id, tile_name)




    def _handle_discard(self, player_id, tile_name):
        tile_name_clean = str(tile_name).strip().replace(" ", "")
        print(f"🧱 棄牌加入：player={player_id}, tile={tile_name_clean}")

        layout = self.get_discard_layout_by_player_id(player_id)
        if not layout:
            print(f"❌ 找不到棄牌 layout（player={player_id}）")
            return

        direction = self.discard_direction_map.get(player_id, "bottom")

        filename = get_tile_image_filename(tile_name_clean)
        if not filename or not os.path.exists(filename):
            print(f"❌ 牌圖不存在：{filename}")
            return

        base_pix = QPixmap(filename)
        if base_pix.isNull():
            print(f"⚠️ 載入失敗：{filename}")
            return

        # ✅ 統一尺寸（橫放 45x30）並保持比例
        target_size = QSize(45, 30)
        scaled = base_pix.scaled(target_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)

        # 旋轉方向
        if direction == "top":
            scaled = scaled.transformed(QTransform().rotate(180), Qt.SmoothTransformation)
        elif direction == "left":
            scaled = scaled.transformed(QTransform().rotate(90), Qt.SmoothTransformation)
        elif direction == "right":
            scaled = scaled.transformed(QTransform().rotate(-90), Qt.SmoothTransformation)

        # 放到 QLabel
        label = QLabel()
        label.setPixmap(scaled)
        label.setFixedSize(target_size)
        label.setStyleSheet("margin:0; padding:0; background:transparent;")
        label.setContentsMargins(0, 0, 0, 0)
        label.tile_name = tile_name_clean  # ✅ 記住原始牌名（移除用）

        if not hasattr(layout, "discard_tiles"):
            layout.discard_tiles = []
        layout.discard_tiles.append(label)

        MAX_PER_LINE = 6
        # 先清掉重排
        while layout.count():
            it = layout.takeAt(0)
            w = it.widget()
            if w:
                w.setParent(None)

        total = len(layout.discard_tiles)
        total_rows = (total - 1) // MAX_PER_LINE + 1  # 用於「往上新增一行」

        # 按方向排版
        for idx, tile_w in enumerate(layout.discard_tiles):
            if direction == "right":  # 玩家2：由下往上，滿一列後往左
                col = idx // MAX_PER_LINE
                row = MAX_PER_LINE - 1 - (idx % MAX_PER_LINE)
                layout.addWidget(tile_w, row, col, alignment=Qt.AlignBottom | Qt.AlignRight)

            elif direction == "left":  # 玩家4：由上往下，滿一列後往右
                total_cols = (len(layout.discard_tiles) - 1) // MAX_PER_LINE + 1
                col = total_cols - 1 - (idx // MAX_PER_LINE)
                row = idx % MAX_PER_LINE
                layout.addWidget(tile_w, row, col, alignment=Qt.AlignTop | Qt.AlignRight)

            elif direction == "top":  # ✅ 玩家3：先從右到左，滿一行後「往上」新增一行
                row_idx = idx // MAX_PER_LINE
                col_idx = idx % MAX_PER_LINE
                row = total_rows - 1 - row_idx          # 第一行在最下方，再往上疊
                col = MAX_PER_LINE - 1 - col_idx        # 從右到左擺
                layout.addWidget(tile_w, row, col, alignment=Qt.AlignTop | Qt.AlignRight)

            else:  # 玩家1：由左到右，滿一行後往上
                row = idx // MAX_PER_LINE
                col = idx % MAX_PER_LINE
                layout.addWidget(tile_w, row, col, alignment=Qt.AlignBottom | Qt.AlignLeft)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.update()
        self.central_widget.update()
        self.central_widget.repaint()
        self.update()
        self.repaint()

        print(f"✅ 已排入，共 {len(layout.discard_tiles)} 張（player={player_id}）")





    def get_discard_layout_by_player_id(self, player_id):
        return {
            self.ordered_players[0]["玩家ID"]: self.bottomDiscardGridLayout,
            self.ordered_players[1]["玩家ID"]: self.rightDiscardGridLayout,
            self.ordered_players[2]["玩家ID"]: self.topDiscardGridLayout,
            self.ordered_players[3]["玩家ID"]: self.leftDiscardGridLayout,
        }.get(player_id, None)





        
    

    def setup_center_area(self):
        self.center_widget = QWidget()
        self.center_layout = QVBoxLayout(self.center_widget)
        self.center_layout.setAlignment(Qt.AlignCenter)
        self.center_layout.setContentsMargins(0, 0, 0, 0)

        # 上方莊家資訊
        self.dealer_label = QLabel("莊家：載入中...")
        self.dealer_label.setStyleSheet("""
            color: white;
            font-size: 16px;
            font-weight: bold;
            padding: 5px;
        """)
        self.dealer_label.setAlignment(Qt.AlignCenter)

        # 中央遊戲資訊（會被四方棄牌包住）
        self.game_info_label = QLabel("遊戲資訊載入中...")
        self.game_info_label.setStyleSheet("""
            background-color: orange;
            color: white;
            font-size: 16px;
            font-weight: bold;
            padding: 10px;
            border-radius: 10px;
            border: 2px solid #fff;
        """)
        self.game_info_label.setFixedSize(220, 80)
        self.game_info_label.setAlignment(Qt.AlignCenter)

        # 四個棄牌區（GridLayout）
        self.topDiscardGridLayout = QGridLayout()
        self.rightDiscardGridLayout = QGridLayout()
        self.bottomDiscardGridLayout = QGridLayout()
        self.leftDiscardGridLayout = QGridLayout()

        # 讓每家棄牌「緊貼」：零間距、零邊距、從左上開始排
        for lay in (
            self.topDiscardGridLayout,
            self.rightDiscardGridLayout,
            self.bottomDiscardGridLayout,
            self.leftDiscardGridLayout,
        ):
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(0)
            lay.setHorizontalSpacing(0)
            lay.setVerticalSpacing(0)
            lay.setAlignment(Qt.AlignLeft | Qt.AlignTop)

        # 中央 3x3：四方棄牌包住資訊牌
        self.discard_layout = QGridLayout()
        self.discard_layout.setContentsMargins(0, 0, 0, 0)
        self.discard_layout.setSpacing(0)  # 中央容器也設 0，避免多餘空隙
        self.discard_layout.addLayout(self.topDiscardGridLayout,    0, 1)
        self.discard_layout.addLayout(self.leftDiscardGridLayout,   1, 0)
        self.discard_layout.addWidget(self.game_info_label,         1, 1, alignment=Qt.AlignCenter)
        self.discard_layout.addLayout(self.rightDiscardGridLayout,  1, 2)
        self.discard_layout.addLayout(self.bottomDiscardGridLayout, 2, 1)

        discard_container = QWidget()
        discard_container.setLayout(self.discard_layout)

        self.center_layout.addWidget(self.dealer_label, alignment=Qt.AlignHCenter)
        self.center_layout.addWidget(discard_container, alignment=Qt.AlignHCenter)
        self.grid.addWidget(self.center_widget, 1, 1, alignment=Qt.AlignCenter)

        # 每位玩家的視角方向（給旋轉用）
        self.discard_direction_map = {
            self.ordered_players[0]["玩家ID"]: "bottom",  # 自己
            self.ordered_players[1]["玩家ID"]: "right",   # 右家
            self.ordered_players[2]["玩家ID"]: "top",     # 上家
            self.ordered_players[3]["玩家ID"]: "left",    # 左家
        }

    def setup_melds_panel(self):
        """左下角的副露列（吃/碰/明槓），只顯示自己的副露。"""
        from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel
        self.melds_container = QWidget(self)
        self.melds_container.setObjectName("meldsContainer")
        self.melds_container.setStyleSheet("""
            QWidget#meldsContainer { background: rgba(0,0,0,0.18); border-radius: 8px; }
        """)
        self.melds_layout = QHBoxLayout(self.melds_container)
        self.melds_layout.setContentsMargins(6, 6, 6, 6)
        self.melds_layout.setSpacing(4)

        # 內部用來一組一組橫排
        self.my_meld_rows = []   # list[QHBoxLayout]
        self.my_melds = []       # list[list[str]]  純資料，之後若要重繪可用

        # 放到格線左下角：(row=2, col=0) 這格目前空著
        #self.grid.addWidget(self.melds_container, 2, 0, alignment=Qt.AlignLeft | Qt.AlignBottom)

    def _create_tile_label(self, tile_name, w=36, h=54):
        """建立一個牌圖 QLabel（維持比例，大小略小於手牌）。"""
        from PySide6.QtWidgets import QLabel
        name = str(tile_name).strip().replace(" ", "")
        filename = get_tile_image_filename(name)
        lbl = QLabel()
        lbl.setFixedSize(w, h)
        if filename and os.path.exists(filename):
            pix = QPixmap(filename).scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            lbl.setPixmap(pix)
            lbl.setStyleSheet("background: transparent; margin:0; padding:0;")
        else:
            lbl.setStyleSheet("background:#a33; border:1px solid #fff;")  # 找不到圖時好排查
        return lbl



    def add_exposed_meld(self, player_id, tiles):
        """收到鳴牌（吃/碰/槓）後，呼叫 UI 顯示"""
        if isinstance(tiles, str):
            tiles = [tiles]
        # 🔑 玩家1照舊，AI 也要顯示
        self.show_meld_ui_signal.emit(player_id, tiles)


 
    import ast

    def _add_exposed_meld_ui(self, player_id, tiles):
        """
        鳴牌後翻開對應的手牌：
        - 玩家1（自己）：顯示在左下角副露區
        - AI（三家）：用 replaceWidget() 把背牌換成正面牌
        * 右家：最下面的背牌開始往上翻
        * 對家：最左邊的背牌開始往右翻
        * 左家：最上面的背牌開始往下翻
        - 暗槓：自己翻開灰灰的，AI 保持背面
        - 加槓：在原本的碰補上 1 張
        - 避免重複顯示：self.exposed_melds
        - 避免覆蓋：self.meld_index 紀錄已翻開數量
        """

        # === tiles 格式處理 ===
        if isinstance(tiles, str):
            try:
                tiles = ast.literal_eval(tiles)
            except Exception:
                tiles = [tiles]
        if not isinstance(tiles, list):
            print(f"⚠️ 無效的副露 tiles: {tiles}")
            return
       

        # === ✅ 加槓檢查 ===
        if len(tiles) == 4:
            base = tiles[0]
            existing_melds = self.exposed_melds.get(player_id, [])
            for idx, meld in enumerate(existing_melds):
                if len(meld) == 3 and all(t == base for t in meld):
                    meld.append(base)
                    print(f"🔄 玩家 {player_id} 加槓升級：{meld}")
                    self._append_tile_to_meld_ui(player_id, base, meld_index=idx)
                    return

        # === 去重檢查 ===
        if tiles in self.exposed_melds.get(player_id, []):
            print(f"⏭ 玩家 {player_id} 的鳴牌已存在，跳過：{tiles}")
            return
        else:
            self.exposed_melds[player_id].append(tiles.copy())


        # === 判斷暗槓 / 明槓 ===
        kong_type = None
        if len(tiles) == 4 and all(t == tiles[0] for t in tiles):
            tile_name = tiles[0]
            from_pid = getattr(self, "last_discard_player", None)
            from_tile = getattr(self, "last_discard_tile", None)

            # ✅ 如果來源不是別人丟的那張牌 → 暗槓
            if from_tile != tile_name or from_pid == player_id or from_pid is None:
                kong_type = "暗槓"
            else:
                kong_type = "明槓"


        # === 玩家1（自己） → 顯示在副露區 ===
        if player_id == self.player_id:
            w, h = 30, 45
            row_layout = QHBoxLayout()
            row_layout.setSpacing(2)
            row_layout.setContentsMargins(0, 0, 0, 0)

            
            # 🔑 暗槓判斷（自己）
            if kong_type == "暗槓":
                print(f"🔒 玩家 {player_id} 暗槓 → 自己翻開 (灰牌)")
                for tile in tiles:
                    filename = get_tile_image_filename(tile)
                    if filename and os.path.exists(filename):
                        pixmap = QPixmap(filename).scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)

                        # 灰化處理
                        gray_pixmap = QPixmap(pixmap.size())
                        gray_pixmap.fill(Qt.transparent)
                        painter = QPainter(gray_pixmap)
                        painter.drawPixmap(0, 0, pixmap)
                        painter.fillRect(gray_pixmap.rect(), QColor(100, 100, 100, 120))
                        painter.end()
                        pixmap = gray_pixmap

                        lbl = QLabel()
                        lbl.setPixmap(pixmap)
                        lbl.setFixedSize(w, h)
                        lbl.setStyleSheet("background: transparent; margin:0; padding:0;")
                        row_layout.addWidget(lbl)
            else:
                # 普通吃/碰/明槓
                for tile in tiles:
                    filename = get_tile_image_filename(tile)
                    if filename and os.path.exists(filename):
                        pixmap = QPixmap(filename).scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                        lbl = QLabel()
                        lbl.setPixmap(pixmap)
                        lbl.setFixedSize(w, h)
                        lbl.setStyleSheet("background: transparent; margin:0; padding:0;")
                        row_layout.addWidget(lbl)

            self.melds_layout.addLayout(row_layout)
            print(f"✅ 玩家 {player_id} 鳴牌翻開（自己）：{tiles}")
            return

        # === AI（三家） → 翻開背牌 ===
        if player_id == self.ordered_players[1]["玩家ID"]:  # 右家
            layout = self.player2_layout
            start = layout.count() - self.meld_index[player_id] - len(tiles)
            indexes = list(range(start, start + len(tiles)))

        elif player_id == self.ordered_players[2]["玩家ID"]:  # 對家
            layout = self.player3_layout
            start = self.meld_index[player_id]
            indexes = list(range(start, start + len(tiles)))

        elif player_id == self.ordered_players[3]["玩家ID"]:  # 左家
            layout = self.player4_layout
            start = self.meld_index[player_id]
            indexes = list(range(start, start + len(tiles)))

        else:
            print(f"⚠️ 找不到玩家 {player_id} 的 layout")
            return

        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)

        # === AI 的暗槓判斷 ===
        if kong_type == "暗槓":
            print(f"🔒 玩家 {player_id} 暗槓 → 保持背面")
            return

        # === 翻開（逐張替換背牌） ===
        for idx, tile in zip(indexes, tiles):
            if idx < 0 or idx >= layout.count():
                continue
            old_item = layout.itemAt(idx)
            if not old_item:
                continue
            old_widget = old_item.widget()
            if not old_widget:
                continue

            w, h = old_widget.size().width(), old_widget.size().height()
            shrink_ratio = 0.95
            scale_w = int(w * shrink_ratio)
            scale_h = int(h * shrink_ratio)

            filename = get_tile_image_filename(tile)
            lbl = QLabel()
            if filename and os.path.exists(filename):
                pixmap = QPixmap(filename)
                direction = self.discard_direction_map.get(player_id, "bottom")
                if direction == "top":
                    pixmap = pixmap.transformed(QTransform().rotate(180), Qt.SmoothTransformation)
                elif direction == "left":
                    pixmap = pixmap.transformed(QTransform().rotate(90), Qt.SmoothTransformation)
                elif direction == "right":
                    pixmap = pixmap.transformed(QTransform().rotate(-90), Qt.SmoothTransformation)

                pixmap = pixmap.scaled(scale_w, scale_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                lbl.setPixmap(pixmap)
            else:
                lbl.setStyleSheet("background:#a33; border:1px solid #fff;")

            lbl.setFixedSize(w, h)
            lbl.setContentsMargins((w - scale_w) // 2, (h - scale_h) // 2,
                                (w - scale_w) // 2, (h - scale_h) // 2)
            lbl.setStyleSheet("background: transparent;")

            layout.replaceWidget(old_widget, lbl)
            old_widget.deleteLater()

        self.meld_index[player_id] += len(tiles)
        print(f"✅ 玩家 {player_id} 鳴牌翻開：{tiles}")

    def _append_tile_to_meld_ui(self, player_id, tile, meld_index=None):
        """
        加槓：在已有的碰牌組 UI 後補上一張 tile
        確保位置正確，不會新開一組
        """
        filename = get_tile_image_filename(tile)

        # === 玩家自己 ===
        if player_id == self.player_id:
            w, h = 30, 45
            lbl = QLabel()
            if filename and os.path.exists(filename):
                pixmap = QPixmap(filename).scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                lbl.setPixmap(pixmap)
            lbl.setFixedSize(w, h)
            lbl.setStyleSheet("background: transparent; margin:0; padding:0;")

            # 根據 meld_index 找到正確的碰牌組
            if meld_index is not None and meld_index < self.melds_layout.count():
                target_layout_item = self.melds_layout.itemAt(meld_index)
                if isinstance(target_layout_item, QHBoxLayout):
                    target_layout_item.addWidget(lbl)
                    print(f"✅ 玩家 {player_id} 加槓 UI 補上一張：{tile}")
            return

        # === AI 三家 ===
        if player_id == self.ordered_players[1]["玩家ID"]:
            layout = self.player2_layout
            direction = "right"
        elif player_id == self.ordered_players[2]["玩家ID"]:
            layout = self.player3_layout
            direction = "top"
        elif player_id == self.ordered_players[3]["玩家ID"]:
            layout = self.player4_layout
            direction = "left"
        else:
            print(f"⚠️ 找不到玩家 {player_id} 的 layout (加槓 UI)")
            return

        if layout.count() == 0:
            return

        ref_widget = layout.itemAt(layout.count() - 1).widget()
        if not ref_widget:
            return

        w, h = ref_widget.size().width(), ref_widget.size().height()
        shrink_ratio = 0.95
        scale_w = int(w * shrink_ratio)
        scale_h = int(h * shrink_ratio)

        lbl = QLabel()
        if filename and os.path.exists(filename):
            pixmap = QPixmap(filename)
            if direction == "top":
                pixmap = pixmap.transformed(QTransform().rotate(180), Qt.SmoothTransformation)
            elif direction == "left":
                pixmap = pixmap.transformed(QTransform().rotate(90), Qt.SmoothTransformation)
            elif direction == "right":
                pixmap = pixmap.transformed(QTransform().rotate(-90), Qt.SmoothTransformation)
            pixmap = pixmap.scaled(scale_w, scale_h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            lbl.setPixmap(pixmap)
        else:
            lbl.setStyleSheet("background:#a33; border:1px solid #fff;")

        lbl.setFixedSize(w, h)
        lbl.setContentsMargins((w - scale_w) // 2, (h - scale_h) // 2,
                            (w - scale_w) // 2, (h - scale_h) // 2)
        lbl.setStyleSheet("background: transparent;")

        layout.addWidget(lbl)
        print(f"✅ 玩家 {player_id} 加槓 UI 補上一張：{tile}")



    def get_expected_hand_size(self):
        """
        根據 /games/{room_id}/players/{player_id} 實際手牌長度，
        精確決定目前手牌格數（解決吃/碰/槓後不同步問題）。
        """
        try:
            res = requests.get(f"{API_URL}/games/{self.room_id}/players/{self.player_id}")
            data = res.json()
            if data.get("status") == "success":
                hand = data["data"].get("手牌") or data["data"].get("hand", [])
                if isinstance(hand, list) and len(hand) > 0:
                    return len(hand)
        except Exception as e:
            print(f"⚠️ 取手牌長度失敗：{e}")
        return 16


    def clear_action_bar(self):
        """清空並隱藏操作面板"""
        if hasattr(self, "action_bar_layout"):
            while self.action_bar_layout.count():
                item = self.action_bar_layout.takeAt(0)
                w = item.widget()
                if w:
                    w.deleteLater()
            self.action_bar_container.setVisible(False)

    def show_action_buttons(self, can_actions, options):
        """
        在面板上顯示第一層動作按鈕：
        - 固定順序：吃、碰、槓、胡、過
        - 「過」只要有任何行動就顯示
        - 「出」不做按鈕，維持原本點手牌出牌的操作
        """
        self.clear_action_bar()
        if not can_actions:
            return

        order = ["吃", "碰", "槓", "胡", "過"]
        show_any = False
        for a in order:
            if a == "過":
                # 只要有任何可行動，就顯示「過」
                if can_actions:
                    btn = QPushButton("過")
                    btn.clicked.connect(lambda _, aa="過": self._on_action_click(aa, options))
                    self.action_bar_layout.addWidget(btn)
                    show_any = True
                continue

            if a in can_actions:
                btn = QPushButton(a)
                btn.clicked.connect(lambda _, aa=a: self._on_action_click(aa, options))
                self.action_bar_layout.addWidget(btn)
                show_any = True

        self.action_bar_container.setVisible(show_any)

    def _on_action_click(self, action, options):
        """
        第一層按鈕點擊後的行為：
        - 胡/過：直接送
        - 吃/碰/槓：若有多組，在面板上顯示第二層組合按鈕；只一組就直接送
        """
        if action in ("過", "胡"):
            self.send_action(action)
            self.clear_action_bar()
            return

        if action in ("吃", "碰", "槓"):
            melds = (options or {}).get(action, []) or []
            # 容錯：若後端沒給，沿用你原本的補齊規則（由最後一張棄牌猜測）
            if not melds and hasattr(self, "last_discard_tile") and self.last_discard_tile:
                if action == "碰":
                    melds = [[self.last_discard_tile] * 3]
                elif action == "槓":
                    melds = [[self.last_discard_tile] * 4]

            # 注意：在「輪到你出牌」的槓，多半是暗/加槓，ws 的選項可能是 ["1條","1萬"]（字串清單 而非 list of list）
            # 這裡統一轉成列表列表以便處理
            if melds and all(isinstance(x, str) for x in melds):
                melds = [[x] for x in melds]

            if len(melds) <= 1:
                # 0 組 → 當作過；1 組 → 直接送
                if len(melds) == 1:
                    self.send_action(
                        action,
                        melds[0],
                        from_tile=getattr(self, "last_discard_tile", None),
                        from_player_id=getattr(self, "last_discard_player", None)
                    )
                else:
                    self.send_action("過")
                self.clear_action_bar()
                return

            # 多組 → 在面板上顯示第二層
            self.show_meld_set_buttons(action, melds, fallback_options=options)
            return

        # 其它（理論上不會有）直接清面板
        self.clear_action_bar()

    def show_meld_set_buttons(self, action_label, meld_sets, fallback_options=None):
        """
        在面板上顯示第二層「組合選擇」按鈕（例如吃/碰/槓有多組）；
        每個組合一顆按鈕；並提供「返回」與「過」。
        """
        self.clear_action_bar()
        if not meld_sets:
            # 沒組合可選，視同「過」
            self._on_action_click("過", fallback_options or {})
            return

        # 返回鍵（回到第一層）
        back_btn = QPushButton("返回")
        back_btn.clicked.connect(lambda: self.show_action_buttons(self.last_can_actions, self.pending_meld_options))
        self.action_bar_layout.addWidget(back_btn)

        # 每組一顆按鈕
        for tiles in meld_sets:
            text = " ".join(tiles) if isinstance(tiles, list) else str(tiles)
            b = QPushButton(text)
            b.clicked.connect(lambda _, t=tiles: (
                self.send_action(
                    action_label,
                    t,
                    from_tile=getattr(self, "last_discard_tile", None),
                    from_player_id=getattr(self, "last_discard_player", None)
                ),
                self.clear_action_bar()  # ✅ 點完關掉選單
            ))
            self.action_bar_layout.addWidget(b)
        # 直接過
        pass_btn = QPushButton("過")
        pass_btn.clicked.connect(lambda: self._on_action_click("過", fallback_options or {}))
        self.action_bar_layout.addWidget(pass_btn)

        self.action_bar_container.setVisible(True)


    def setup_players(self):
        if not hasattr(self, "ordered_players") or not self.ordered_players:
            print("⚠️ ordered_players 是空，無法設定玩家位置")
            return

        if len(self.ordered_players) >= 1:
            self.setup_player1(self.ordered_players[0])
        if len(self.ordered_players) >= 2:
            self.setup_player2(self.ordered_players[1])
        if len(self.ordered_players) >= 3:
            self.setup_player3(self.ordered_players[2])
        if len(self.ordered_players) >= 4:
            self.setup_player4(self.ordered_players[3])



    def setup_player1(self, player):
        """
        底部（自己）玩家區：
        - 只建立 layout 和操作面板，不主動打 API
        - 手牌一開始留空，等 WebSocket / API 更新後由 refresh_hand_tiles 補上
        - 副露區固定在手牌左邊
        """
        # 清空或建立手牌 layout
        if hasattr(self, "player1_layout"):
            while self.player1_layout.count():
                item = self.player1_layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()
        else:
            self.player1_layout = QHBoxLayout()
            self.player1_layout.setContentsMargins(0, 0, 0, 0)
            self.player1_layout.setSpacing(4)
            self.player1_layout.setDirection(QBoxLayout.LeftToRight)

        # 容器
        hand_container = QWidget()
        hand_container.setLayout(self.player1_layout)
        hand_container.setFixedHeight(60)

        meld_container = self.melds_container
        meld_container.setFixedHeight(60)

        # ==== 操作面板（手牌上方） ====
        if not hasattr(self, "action_bar_container"):
            self.action_bar_container = QWidget()
            self.action_bar_container.setObjectName("actionBar")
            self.action_bar_container.setFixedHeight(50)
            self.action_bar_container.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
            self.action_bar_container.setStyleSheet("""
                QWidget#actionBar {
                    background: rgba(0,0,0,0.25);
                    border-radius: 6px;
                }
                QWidget#actionBar QPushButton {
                    padding: 6px 10px;
                    font-weight: bold;
                    border: 1px solid rgba(255,255,255,0.35);
                    border-radius: 6px;
                    color: #fff;
                    background: rgba(255,255,255,0.10);
                }
                QWidget#actionBar QPushButton:hover {
                    background: rgba(255,255,255,0.18);
                }
                QWidget#actionBar QPushButton:disabled {
                    color: rgba(255,255,255,0.5);
                    background: rgba(255,255,255,0.08);
                }
            """)
            self.action_bar_layout = QHBoxLayout(self.action_bar_container)
            self.action_bar_layout.setContentsMargins(6, 6, 6, 6)
            self.action_bar_layout.setSpacing(6)
            self.action_bar_container.setVisible(False)

        # 🔰 排列：副露在左，手牌在右
        bottom_row = QHBoxLayout()
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.setSpacing(0)
        bottom_row.addWidget(meld_container, 0, Qt.AlignBottom)
        bottom_row.addWidget(hand_container, 0, Qt.AlignBottom)

        # 玩家標籤
        player_label = QLabel(f"玩家 ID {player['玩家ID']} (風位 {player['自風']})")
        player_label.setStyleSheet("color: white; font-size: 14px;")
        player_label.setAlignment(Qt.AlignCenter)

        layout_with_label = QVBoxLayout()
        layout_with_label.setContentsMargins(0, 0, 0, 0)
        layout_with_label.setSpacing(4)
        layout_with_label.addWidget(self.action_bar_container, 0, Qt.AlignLeft)
        layout_with_label.addLayout(bottom_row)
        layout_with_label.addWidget(player_label)

        container = QWidget()
        container.setLayout(layout_with_label)

        # 整體放中央下方
        self.grid.addWidget(container, 2, 1, alignment=Qt.AlignBottom | Qt.AlignHCenter)

    def setup_player2(self, player):
        if hasattr(self, "player2_layout"):
            while self.player2_layout.count():
                item = self.player2_layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()
        else:
            self.player2_layout = QVBoxLayout()
            self.player2_layout.setContentsMargins(0, 0, 0, 0)
            self.player2_layout.setSpacing(0)

        tile_container = QWidget()
        tile_container.setLayout(self.player2_layout)

        player_label = QLabel(f"玩家 ID {player['玩家ID']} (風位 {player['自風']})")
        player_label.setStyleSheet("color: white; font-size: 14px; padding-left: 5px;")
        player_label.setAlignment(Qt.AlignVCenter)

        layout_with_label = QHBoxLayout()
        layout_with_label.setContentsMargins(0, 0, 0, 0)
        layout_with_label.setSpacing(5)
        layout_with_label.addWidget(tile_container)
        layout_with_label.addWidget(player_label, alignment=Qt.AlignVCenter)

        outer = QWidget()
        outer.setLayout(layout_with_label)

        if player["玩家ID"] == self.player_id:
            try:
                response = requests.get(f"{API_URL}/games/{self.room_id}/players/{self.player_id}")
                data = response.json()
                if data.get("status") == "success":
                    hand = data["data"].get("手牌") or data["data"].get("hand")
                    if hand is None:
                        raise KeyError("手牌")
                    while self.player2_layout.count():
                        item = self.player2_layout.takeAt(0)
                        widget = item.widget()
                        if widget:
                            widget.deleteLater()
                    for tile_name in hand:
                        tile = HoverableTile(tile_name, self, self.player2_layout)
                        tile.setFixedSize(60, 40)
                        self.player2_layout.addWidget(tile)
                else:
                    self.show_error(f"無法取得玩家手牌：{data.get('message', '未知錯誤')}")
            except Exception as e:
                self.show_error(f"無法取得玩家手牌：{e}")
        else:
            tile_img = QPixmap(os.path.join(TILE_DIR, "tile_side.png"))
            tile_style = "background-color: gray;" if tile_img.isNull() else ""
            tile_img = tile_img.scaled(60, 40, Qt.KeepAspectRatio) if not tile_img.isNull() else None

            for _ in range(16):
                tile = QLabel()
                tile.setFixedSize(60, 40)
                if tile_img:
                    tile.setPixmap(tile_img)
                else:
                    tile.setStyleSheet(tile_style)
                self.player2_layout.addWidget(tile)

        self.grid.addWidget(outer, 1, 2, alignment=Qt.AlignVCenter | Qt.AlignRight)


    def setup_player3(self, player):
        if hasattr(self, "player3_layout"):
            while self.player3_layout.count():
                item = self.player3_layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()
        else:
            self.player3_layout = QHBoxLayout()
            self.player3_layout.setContentsMargins(0, 0, 0, 0)
            self.player3_layout.setSpacing(0)

        tile_container = QWidget()
        tile_container.setLayout(self.player3_layout)

        player_label = QLabel(f"玩家 ID {player['玩家ID']} (風位 {player['自風']})")
        player_label.setStyleSheet("color: white; font-size: 14px;")
        player_label.setAlignment(Qt.AlignCenter)

        layout_with_label = QVBoxLayout()
        layout_with_label.setContentsMargins(0, 0, 0, 0)
        layout_with_label.setSpacing(5)
        layout_with_label.addWidget(player_label, alignment=Qt.AlignHCenter)
        layout_with_label.addWidget(tile_container, alignment=Qt.AlignHCenter)

        outer = QWidget()
        outer.setLayout(layout_with_label)

        if player["玩家ID"] == self.player_id:
            try:
                response = requests.get(f"{API_URL}/games/{self.room_id}/players/{self.player_id}")
                data = response.json()
                if data.get("status") == "success":
                    hand = data["data"].get("手牌") or data["data"].get("hand")
                    if hand is None:
                        raise KeyError("手牌")
                    while self.player3_layout.count():
                        item = self.player3_layout.takeAt(0)
                        widget = item.widget()
                        if widget:
                            widget.deleteLater()
                    for tile_name in hand:
                        tile = HoverableTile(tile_name, self, self.player3_layout)
                        tile.setFixedSize(40, 60)
                        self.player3_layout.addWidget(tile)
                else:
                    self.show_error(f"無法取得玩家手牌：{data.get('message', '未知錯誤')}")
            except Exception as e:
                self.show_error(f"無法取得玩家手牌：{e}")
        else:
            tile_img = QPixmap(os.path.join(TILE_DIR, "tile_back.png"))
            tile_style = "background-color: gray;" if tile_img.isNull() else ""
            tile_img = tile_img.scaled(40, 60, Qt.KeepAspectRatio) if not tile_img.isNull() else None

            for _ in range(16):
                tile = QLabel()
                tile.setFixedSize(40, 60)
                if tile_img:
                    tile.setPixmap(tile_img)
                else:
                    tile.setStyleSheet(tile_style)
                self.player3_layout.addWidget(tile)

        self.grid.addWidget(outer, 0, 1, alignment=Qt.AlignTop | Qt.AlignHCenter)


    def setup_player4(self, player):
        if hasattr(self, "player4_layout"):
            while self.player4_layout.count():
                item = self.player4_layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()
        else:
            self.player4_layout = QVBoxLayout()
            self.player4_layout.setContentsMargins(0, 0, 0, 0)
            self.player4_layout.setSpacing(0)

        tile_container = QWidget()
        tile_container.setLayout(self.player4_layout)

        player_label = QLabel(f"玩家 ID {player['玩家ID']} (風位 {player['自風']})")
        player_label.setStyleSheet("color: white; font-size: 14px; padding-right: 5px;")
        player_label.setAlignment(Qt.AlignVCenter)

        layout_with_label = QHBoxLayout()
        layout_with_label.setContentsMargins(0, 0, 0, 0)
        layout_with_label.setSpacing(5)
        layout_with_label.addWidget(player_label, alignment=Qt.AlignVCenter)
        layout_with_label.addWidget(tile_container)

        outer = QWidget()
        outer.setLayout(layout_with_label)

        if player["玩家ID"] == self.player_id:
            try:
                response = requests.get(f"{API_URL}/games/{self.room_id}/players/{self.player_id}")
                data = response.json()
                if data.get("status") == "success":
                    hand = data["data"].get("手牌") or data["data"].get("hand")
                    if hand is None:
                        raise KeyError("手牌")
                    while self.player4_layout.count():
                        item = self.player4_layout.takeAt(0)
                        widget = item.widget()
                        if widget:
                            widget.deleteLater()
                    for tile_name in hand:
                        tile = HoverableTile(tile_name, self, self.player4_layout)
                        tile.setFixedSize(60, 40)
                        self.player4_layout.addWidget(tile)
                else:
                    self.show_error(f"無法取得玩家手牌：{data.get('message', '未知錯誤')}")
            except Exception as e:
                self.show_error(f"無法取得玩家手牌：{e}")
        else:
            tile_img = QPixmap(os.path.join(TILE_DIR, "tile_side.png"))
            tile_style = "background-color: gray;" if tile_img.isNull() else ""
            tile_img = tile_img.scaled(60, 40, Qt.KeepAspectRatio) if not tile_img.isNull() else None

            for _ in range(16):
                tile = QLabel()
                tile.setFixedSize(60, 40)
                if tile_img:
                    tile.setPixmap(tile_img)
                else:
                    tile.setStyleSheet(tile_style)
                self.player4_layout.addWidget(tile)

        self.grid.addWidget(outer, 1, 0, alignment=Qt.AlignVCenter | Qt.AlignLeft)


    def load_game_info(self):
        try:
            response = requests.get(f"{API_URL}/games/{self.room_id}")
            data = response.json()
            if data["status"] != "success":
                raise Exception(data.get("message", "無法載入遊戲資訊"))

            game_data = data["data"]

            # === 場風 ===
            wind = wind_map.get(game_data.get("場風"), -1)
            wind_name = self.wind_name(wind) if wind != -1 else "未知"

            # === 局數 & 巡數 ===
            round_count = game_data.get("局數", 1)
            turn = game_data.get("巡數", 1)

            # === 當前玩家 ===
            current_player = game_data.get("目前玩家", {}).get("玩家ID")

            # === 最後打出的牌 ===
            last_tile = game_data.get("最後打出的牌")
            info_text = f"風圈：{wind_name}\n第 {round_count} 局・第 {turn} 巡\n當前玩家：ID {current_player}"
            if last_tile:
                info_text += f"\n最後打出的牌：{last_tile}"

            self.game_info_label.setText(info_text)
            # === 初始化剩餘牌數（台麻無花固定開局 71 張） ===
            try:
                if not hasattr(self, "_remaining_inited") or not self._remaining_inited:
                    self.remaining_tile_count = 71 - 14
                    self._remaining_inited = True
                    print("🧮 初始化剩餘牌數：固定 71 張扣掉不能摸的 14 張（台麻無花制）")
                self.remaining_tiles_label.setText(f"剩餘牌數： {self.remaining_tile_count}")
            except Exception as e:
                print(f"⚠️ 無法初始化剩餘牌數：{e}")
                self.remaining_tiles_label.setText("剩餘牌數：未知")

            # === 找莊家 ===
            dealer_info = next((p for p in self.players if p.get("自風") == "東"), None)
            if dealer_info:
                kind = "真人" if dealer_info["玩家ID"] > 0 else "AI"
                self.dealer_label.setText(f"莊家：{kind} - ID: {dealer_info['玩家ID']} (東家)")
            else:
                self.dealer_label.setText("莊家：未知")

            # ✅ Debug
            info = ", ".join([f"{p['玩家ID']}:{p['自風']}" for p in self.players])
            dealer_id = dealer_info['玩家ID'] if dealer_info else "未知"
            print(f"👥 玩家風位：{info}")
            print(f"🌀 風圈={wind_name} 第{round_count}局 第{turn}巡 當前玩家={current_player} 莊家={dealer_id}")

            # ✅ 設定出牌權限
            self.update_round_info(game_data, question=None)

            # ✅ 畫自己的副露
            me = next((p for p in game_data.get("玩家資訊", []) if p["玩家ID"] == self.player_id), None)
            if me and isinstance(me.get("鳴牌"), list):
                for meld in me["鳴牌"]:
                    if isinstance(meld, list) and meld:
                        self.add_exposed_meld(self.player_id, meld)

            # ✅ 新增：載入自己的手牌
            try:
                resp = requests.get(f"{API_URL}/games/{self.room_id}/players/{self.player_id}")
                player_data = resp.json()
                if player_data.get("status") == "success":
                    hand = player_data["data"].get("手牌") or player_data["data"].get("hand")
                    if hand:
                        print(f"🀄 初始手牌：{hand}")
                        self.refresh_hand_signal.emit(hand)
                        self.last_valid_hand = hand[:]
                    else:
                        print("⚠️ load_game_info() 取得的手牌是空的")
                else:
                    print(f"❌ 無法取得玩家手牌：{player_data}")
            except Exception as e:
                print(f"⚠️ 載入手牌失敗：{e}")

        except Exception as e:
            self.show_error(f"載入遊戲資訊失敗：{e}")




    def wind_name(self, wind):
        return ["東家", "南家", "西家", "北家"][wind % 4]

    def show_error(self, message):
        QMessageBox.critical(self, "錯誤", message)
    
    def get_relative_player_number(self, wind_value):
        my_wind = None
        for player in self.players:
            if player["玩家ID"] == self.player_id:
                my_wind = wind_map.get(player["自風"], -1)
                break
        if my_wind is None:
            print("⚠️ 找不到自己的風位")
            return -1

        relative_pos = (wind_value - my_wind) % 4
        return relative_pos + 1  # 玩家編號從 1 開始


    def get_player_number_by_id(self, player_id):
        """
        根據玩家 ID 在畫面上的順序（ordered_players）回傳玩家幾（你是1）
        """
        for index, player in enumerate(self.ordered_players):
            if player["玩家ID"] == player_id:
                return index + 1
        return None  # 沒找到


    def update_round_info(self, round_data, played_tile=None, question=None):
        try:
            print(f"📥 update_round_info：{json.dumps(round_data, ensure_ascii=False)}")

            # === 當前玩家 ===
            current_player_info = round_data.get("目前玩家") or {}
            current_player = current_player_info.get("玩家ID")

            # === 場風 ===
            if round_data.get("場風"):
                wind_value_map = {"東": 0, "南": 1, "西": 2, "北": 3}
                wv = wind_value_map.get(round_data["場風"], 0)
                wind_name_text = self.wind_name(wv)
                self.last_wind_name = wind_name_text  # 記錄最新場風
            elif round_data.get("風圈") is not None:
                wind_name_text = self.wind_name(round_data["風圈"])
                self.last_wind_name = wind_name_text
            else:
                # 如果沒傳，沿用上一次
                wind_name_text = getattr(self, "last_wind_name", "未知")

            # === 局數 & 巡數 ===
            if round_data.get("局數") is not None:
                round_count = round_data["局數"]
                self.last_round_count = round_count
            else:
                round_count = getattr(self, "last_round_count", 1)

            if round_data.get("巡數") is not None:
                turn = round_data["巡數"]
                self.last_turn = turn
            else:
                turn = getattr(self, "last_turn", 1)

            

            # === 最後打出的牌 ===
            last_tile = round_data.get("最後打出的牌")
            text = f"風圈：{wind_name_text}\n第 {round_count} 局・第 {turn} 巡\n當前玩家：ID {current_player}"
            if last_tile:
                text += f"\n最後打出的牌：{last_tile}"
            if played_tile:
                text += f"\n剛剛出了：{played_tile}"

            self.game_info_label.setText(text)

            # === 顯示莊家 ===
            dealer_info = next((p for p in self.players if p.get("自風") == "東"), None)
            if dealer_info:
                kind = "真人" if dealer_info["玩家ID"] > 0 else "AI"
                self.dealer_label.setText(f"莊家：{kind} - ID: {dealer_info['玩家ID']} (東家)")
            else:
                self.dealer_label.setText("莊家：未知")

        except Exception as e:
            print(f"❌ 更新 round info 失敗：{e}")
            self.game_info_label.setText("❌ 無法顯示遊戲資訊")
            self.dealer_label.setText("莊家：錯誤")
        
        # === 出牌鎖定判斷 ===
        self.has_played_this_turn = (current_player != self.player_id)


        print(f"🌀 當前玩家：{current_player}，我：{self.player_id}，狀態：{'可出牌' if not self.has_played_this_turn else '鎖定'}")
        # === 同步更新剩餘牌數顯示 ===
        self.remaining_tiles_label.setText(f"剩餘牌數： {self.remaining_tile_count}")

if __name__ == "__main__":
    app = QApplication(sys.argv)

    # ✅ 模擬玩家清單資料（符合現在的 API 回傳格式）
    players = [
        {"玩家ID": 1, "自風": "東"},
        {"玩家ID": 2, "自風": "南"},
        {"玩家ID": -1, "自風": "西"},
        {"玩家ID": -2, "自風": "北"},
    ]

    # ✅ 傳入正確 player_id 和 players
    window = MahjongWindow(
        room_id=1,
        player_id=2,  # 你是玩家 2（南風）
        players=players
    )
    window.show()
    sys.exit(app.exec())






















    

