import asyncio
import json
import os
import sys
import traceback
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
import websockets
from bot.random_tile_bot import RandomTileBot
from utils import MahjongApiClient

BOTS_FILE = os.path.join(os.path.dirname(__file__), "bots.json")
api = MahjongApiClient()
# BASE_URL = "http://127.0.0.1:8000"

# 已經啟動的 bot 連線
active_tasks = {}

async def run_single_bot(room_id: int, player_id: int):
    bot = RandomTileBot(room_id, player_id)
    ws_url = f"ws://127.0.0.1:8000/ws/games/{room_id}?player_id={player_id}"

    while True:
        try:
            async with websockets.connect(ws_url) as websocket:
                print(f"🤖 Bot {player_id} 已連線 {ws_url}")
                while True:
                    msg = await websocket.recv()
                    data = json.loads(msg)
                    # print(f"🧭 [Bot {player_id}] 收到: {data}")
                    action, tile = bot.decide_action(data)
                    if action:
                        resp = api.player_action(room_id, player_id, action, tile)
                        print(f"📤 [Bot {player_id}] 動作: {action} {tile}")
        except Exception as e:
            print(f"❌ [Bot {player_id}] 斷線，立即重連: {e}")
            tb = "".join(traceback.format_exception(e.__class__, e, e.__traceback__))
            print(f"❌ [Bot {player_id}] 送出動作失敗 (type={type(e).__name__}): {e!r}\n{tb}")
            await asyncio.sleep(0)

async def bot_manager():
    while True:
        try:
            if os.path.exists(BOTS_FILE):
                with open(BOTS_FILE, "r", encoding="utf-8") as f:
                    bots = json.load(f)
            else:
                bots = []

            for room_id, player_id in bots:
                key = (room_id, player_id)
                if key not in active_tasks:
                    print(f"🚀 啟動 Bot {player_id} (房間 {room_id})")
                    task = asyncio.create_task(run_single_bot(room_id, player_id))
                    active_tasks[key] = task
        except Exception as e:
            print(f"❌ bot_manager 錯誤: {e}")

        await asyncio.sleep(0)

if __name__ == "__main__":
    asyncio.run(bot_manager())
