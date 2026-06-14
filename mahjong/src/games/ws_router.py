from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from utils import websocket_manager as manager

ws_router = APIRouter(prefix="/ws/games", tags=["ws_games"])

@ws_router.websocket("/{room_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: int):
    try:
        player_id = int(websocket.query_params.get("player_id"))
    except (TypeError, ValueError):
        await websocket.close()
        return

    await manager.connect(room_id, player_id, websocket)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(room_id, player_id)
