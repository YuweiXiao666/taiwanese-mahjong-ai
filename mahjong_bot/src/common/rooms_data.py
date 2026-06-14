from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, Dict

from models.players.player import Player
from errors import RoomOperationError


@dataclass
class RoomConfig:
    """房間設定（可依需求擴充）"""
    max_players: int = 4
    rule: str = "TW16"  # 台灣16張
    allow_flowers: bool = True


class Room:
    def __init__(self, room_id: int, players: Optional[list[Player]] = None,
                 host_id: Optional[int] = None, config: Optional[RoomConfig] = None):
        self.id: int = room_id
        self.players: list[Player] = players or []
        self.status: str = "等待中"  # 等待中/遊玩中/已結束
        self.game = None
        self.host_id: Optional[int] = host_id
        self.created_at: str = datetime.utcnow().isoformat()
        self.updated_at: str = self.created_at
        self.config: RoomConfig = config or RoomConfig()

    # ====== 操作方法 ======
    def add_player(self, player: Player) -> None:
        if self.status != "等待中":
            raise RoomOperationError("房間不在等待狀態，無法加入")
        if self.is_full():
            raise RoomOperationError("房間已滿")
        if self.has_player(player.id):
            raise RoomOperationError("該玩家已加入此房間")
        self.players.append(player)
        if self.host_id is None:
            self.host_id = player.id
        self.touch()

    def remove_player(self, player_id: int) -> None:
        if self.status != "等待中":
            raise RoomOperationError("遊戲進行中不可離開（可依需求調整）")
        self.players = [p for p in self.players if p.id != player_id]
        if self.host_id == player_id:
            self.host_id = self.players[0].id if self.players else None
        self.touch()

    def is_full(self) -> bool:
        return len(self.players) >= self.config.max_players

    def has_player(self, player_id: int) -> bool:
        return any(p.id == player_id for p in self.players)

    def set_status(self, status: str) -> None:
        self.status = status
        self.touch()

    def touch(self) -> None:
        self.updated_at = datetime.utcnow().isoformat()

    def to_dict(self):
        data = {
            "房間ID": self.id,
            "玩家資訊列表": [p.to_dict() for p in self.players],
            "狀態": self.status,
        }
        # 追加資訊（不破壞相容性）
        data["房主ID"] = self.host_id
        data["建立時間"] = self.created_at
        data["更新時間"] = self.updated_at
        data["設定"] = asdict(self.config)
        return data

    def to_summary_dict(self):
        return {
            "房間ID": self.id,
            "玩家ID列表": [p.id for p in self.players],
            "狀態": self.status,
            "房主ID": self.host_id,
            "設定": asdict(self.config),
        }

# ====== 房間儲存與工具 ======
rooms: Dict[int, Room] = {}
next_room_id: int = 1

def create_room(host_id: Optional[int] = None, config: Optional[RoomConfig] = None) -> Room:
    """建立房間並存入全域 rooms"""
    global next_room_id
    rid = next_room_id
    room = Room(rid, players=[], host_id=host_id, config=config)
    rooms[rid] = room
    next_room_id += 1
    return room

def delete_room(room_id: int) -> bool:
    return rooms.pop(room_id, None) is not None

def get_room(room_id: int) -> Optional[Room]:
    return rooms.get(room_id)

def find_room_by_player(player_id: int) -> Optional[Room]:
    for r in rooms.values():
        if r.has_player(player_id):
            return r
    return None


# ====== 驗證與取得工具（供路由/服務使用） ======
class RoomError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


# Preferred names
def require_room(room_id: int) -> Room:
    """Fetch a room or raise RoomError(404) if missing."""
    room = get_room(room_id)
    if not room:
        raise RoomError("房間不存在", status_code=404)
    return room


def require_room_ready_to_start(room: Room) -> None:
    """Validate room is in '等待中' and has enough players to start."""
    if len(room.players) < room.config.max_players:
        raise RoomError("房間內玩家數量不足", status_code=400)
    if room.status != "等待中":
        raise RoomError("房間已在進行或已結束", status_code=400)


def require_game_started(room: Room) -> None:
    """Validate the room game has started (狀態為 遊玩中)."""
    if room.status != "遊玩中":
        raise RoomError("遊戲尚未開始", status_code=400)


def require_player_in_game(room: Room, player_id: int) -> Player:
    """Return player by id or raise if the game not started or player missing."""
    if room.game is None:
        raise RoomError("遊戲尚未開始", status_code=400)
    player = next((p for p in room.game.players if p.id == player_id), None)
    if not player:
        raise RoomError("玩家不存在", status_code=404)
    return player