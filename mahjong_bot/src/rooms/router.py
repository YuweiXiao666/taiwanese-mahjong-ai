from utils.response import success_response

from fastapi import APIRouter
from models import *

from src.common.rooms_data import (
    rooms,
    create_room as create_room_model,
    delete_room as delete_room_model,
    require_room,
)

router = APIRouter(prefix="/rooms", tags=["rooms"])

# 建立新房間
@router.post("")
async def create_room():
    room = create_room_model()
    return success_response(msg="房間建立成功", data={"房間資訊": room.to_dict()})

# 列出所有房間
@router.get("")
async def list_rooms():
    return success_response(msg="房間列表取得成功", data={
        "房間列表": [
            {
                **room.to_summary_dict()
            } for rid, room in rooms.items()
        ]
    })

# 查詢房間資訊
@router.get("/{room_id}")
async def get_room(room_id: int):
    room = require_room(room_id)
    return success_response(msg="房間資訊取得成功", data={"房間資訊": room.to_dict()})

# 真人玩家加入房間
@router.post("/{room_id}/join/human/{player_id}")
async def human_join_room(room_id: int, player_id: int):
    room = require_room(room_id)
    player_obj = Player(wind=len(room.players), id=player_id)
    room.add_player(player_obj)
    return success_response(msg="加入房間成功", data={"房間資訊": room.to_dict()})

# 電腦玩家加入房間
@router.post("/{room_id}/join/ai")
async def ai_join_room(room_id: int):
    room = require_room(room_id)
    existing_ids = {p.id for p in room.players}
    n = -1
    while n in existing_ids:
        n -= 1
    player_id = n

    # 建立 AI 玩家占位（暫無自動行為，後續可擴充）
    player_obj = Player(wind=len(room.players), id=player_id)
    room.add_player(player_obj)
    return success_response(msg="AI 加入房間成功", data={"房間資訊": room.to_dict()})

# 刪除房間
@router.delete("/{room_id}")
async def delete_room(room_id: int):
    if delete_room_model(room_id):
        return success_response(msg=f"房間ID {room_id} 刪除成功", data=None)
    # Let global RoomError/ValueError handlers format errors consistently
    from fastapi import HTTPException
    raise HTTPException(status_code=404, detail="房間不存在")
