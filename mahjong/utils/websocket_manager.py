from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict
import json
import logging
from utils.inline_list_tool import json_pretty_inline_lists


logger = logging.getLogger("websocket")
logger.setLevel(logging.INFO)

class WebSocketManager:
    def __init__(self):
        # 結構：{ room_id: { player_id: websocket } }
        self.active_connections: Dict[int, Dict[int, WebSocket]] = {}

    async def connect(self, room_id: int, player_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.setdefault(room_id, {})[player_id] = websocket
        logger.info(f"房間 {room_id} 的玩家 {player_id} 已連線")

    def disconnect(self, room_id: int, player_id: int):
        if room_id in self.active_connections and player_id in self.active_connections[room_id]:
            del self.active_connections[room_id][player_id]
            logger.info(f"房間 {room_id} 的玩家 {player_id} 已斷線")

            if not self.active_connections[room_id]:
                del self.active_connections[room_id]
                logger.info(f"房間 {room_id} 已無任何玩家，移除該房間")

    async def send_to_player(self, room_id: int, player_id: int, message: dict):
        ws = self.active_connections.get(room_id, {}).get(player_id)
        if ws:
            try:
                await ws.send_text(json_pretty_inline_lists(message))
                logger.info(f"[個人推送] 已傳送給 房間 {room_id} 玩家 {player_id}：{message}")
            except Exception as e:
                logger.warning(f"[個人推送] 傳送失敗：{e}")
        else:
            logger.warning(f"[個人推送] 玩家 {player_id} 在房間 {room_id} 尚未連線")

    async def send_to_other_players(self, room_id: int, exclude_player_id: int, message: dict):
        room_connections = self.active_connections.get(room_id, {})
        if not room_connections:
            logger.warning(f"[群體推送-排除] 房間 {room_id} 無連線玩家")
            return

        for pid, ws in room_connections.items():
            if pid == exclude_player_id:
                continue
            try:
                await ws.send_text(json_pretty_inline_lists(message))
                logger.info(f"[推送給其他人] 傳送給 房間 {room_id} 玩家 {pid}：{message}")
            except Exception as e:
                logger.warning(f"[推送給其他人] 傳送給 玩家 {pid} 失敗：{e}")

    async def broadcast(self, room_id: int, message: dict):
        connections = self.active_connections.get(room_id, {})
        logger.info(f"[廣播] 房間 {room_id} 廣播訊息，共 {len(connections)} 人")

        for player_id, ws in connections.items():
            try:
                await ws.send_text(json_pretty_inline_lists(message))
            except Exception as e:
                logger.warning(f"[廣播] 傳送給 玩家 {player_id} 失敗：{e}")

# 全域唯一 manager 實例，供所有 router 共用
websocket_manager = WebSocketManager()
