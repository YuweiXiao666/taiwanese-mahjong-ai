import json
import sys
from websocket_handler import WebSocketHandler

class AIBot:
    def __init__(self, room_id, player_id, players):
        self.room_id = room_id
        self.player_id = player_id
        self.players = players

        self.ws_handler = WebSocketHandler(
            room_id=room_id,
            player_id=player_id,
            on_message_callback=self.handle_ws_message,
            on_open_callback=self.on_open
        )
        self.ws_handler.start()
        print(f"🤖 AI Bot {player_id} 啟動監聽 WebSocket")

    def on_open(self):
        print(f"🔗 AI Bot {self.player_id} WebSocket 已連線")

    # ====== 主處理：純監聽 ======
    def handle_ws_message(self, data):
        msg_type = data.get("type")
        content = data.get("data", {})

        if msg_type == "遊戲開始":
            print(f"🎬 [AI {self.player_id}] 遊戲開始")
            return

        if msg_type == "輪到你出牌":
            if content.get("玩家ID") == self.player_id:
                print(f"📩 [AI {self.player_id}] 收到出牌提示，可執行：{content.get('可執行動作')}")
            return

        if msg_type == "輪到下一位玩家":
            pid = content.get("玩家ID")
            print(f"➡️ [AI {self.player_id}] 輪到玩家 {pid}")
            return

        if msg_type == "取得玩家動作結果":
            pid = content.get("玩家ID")
            done = content.get("已執行動作") or []
            print(f"📝 [AI {self.player_id}] 玩家 {pid} 動作結果：{done}")
            if content.get("可執行動作") and pid == self.player_id:
                print(f"📩 [AI {self.player_id}] 我可執行：{content.get('可執行動作')}")
            return

        print(f"❔ [AI {self.player_id}] 未知訊息：{msg_type} → {content}")


if __name__ == "__main__":
    if len(sys.argv) >= 4:
        room_id = int(sys.argv[1])
        player_id = int(sys.argv[2])
        players = json.loads(sys.argv[3])
        AIBot(room_id, player_id, players)
    else:
        print("❌ 請提供 room_id, player_id, players")






