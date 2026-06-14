from collections import deque

import asyncio
import threading

from ai.common.clients import WSClient, APIClient
from ai.common.adapters import GameStateAdapter
from ai.common.loaders import JsonLoader
from ai.common.keys import WSEventType as EventType

class GameEventService:
    def __init__(
            self,
            room_id:   int,
            player_id: int,
            ws_url:    str = "ws://127.0.0.1:8000/ws",
            api_url:   str = "http://127.0.0.1:8000",
            timeout:   int = None
    ):
        self.room_id = room_id
        self.player_id = player_id
        self.timeout = timeout

        player_connection_url = f"{ws_url}/games/{room_id}?player_id={player_id}"
        self.ws_client = WSClient(player_connection_url)
        self.api_client = APIClient(api_url)
        self.state_adapter = GameStateAdapter()

        self.game_over_flag = threading.Event()
        self.agent_respond_flag = threading.Event()
        self.timeout_flag = threading.Event()
        self.game_over_flag.clear()
        self.agent_respond_flag.clear()

        self.to_console = False

    async def handle_game_event(self):
        while not self.game_over_flag.is_set():
            try:
                ws_msg = await asyncio.wait_for(
                    self.ws_client.queue.get(),
                    timeout=self.timeout
                )
            except asyncio.TimeoutError:
                self.agent_respond_flag.set()
                self.game_over_flag.set()
                self.timeout_flag.set()
                break
            event_type, data = JsonLoader.load_ws_json(ws_msg)

            if self.to_console: self.logger.info(ws_msg)

            match event_type:
                case EventType.GAME_START:
                    self.state_adapter.handle_game_start(data)
                case EventType.PLAYER_DISCARD_PHASE: # 要判斷是不是自己的牌被搶走並給予 負Reward
                    # 適用情境
                    # ----------------------------------------------------
                    # 自己可以出牌 (需要讓 Agent 做回應)
                    # ----------------------------------------------------
                    available_action_flag = self.state_adapter.handle_phase(data)
                    if available_action_flag:
                        self.updata_public_info()
                        self.updata_player_info()
                        self.agent_respond_flag.set()
                case EventType.PLAYER_ACTION_PHASE:
                    # 適用情境
                    # ----------------------------------------------------
                    # 其他玩家出牌,
                    # 其他玩家鳴牌,
                    # 自己可以鳴牌 (需要讓 Agent 做回應)
                    # ----------------------------------------------------
                    available_action_flag = self.state_adapter.handle_phase(data)

                    if available_action_flag:
                        self.updata_public_info()
                        self.updata_player_info()
                        self.agent_respond_flag.set()

                case EventType.NEXT_PLAYER_TURN:
                    # 減少剩餘牌數?
                    pass
                case EventType.GAME_OVER:
                    self.agent_respond_flag.set()
                    self.game_over_flag.set()
                case _:
                    raise ValueError(f"Unknown game event: {event_type}.")
            
            self._on_update_state()
            self.ws_client.queue.task_done()


    def updata_public_info(self):
        api_dict = self.api_client.get_public_information(self.room_id)
        _, data = JsonLoader.load_api_dict(api_dict)

        # self.state_adapter.handle_last_played_tile(data)
        self.state_adapter.handle_meld(data)
    
    def updata_player_info(self):
        api_dict = self.api_client.get_player_information(self.room_id, self.player_id)
        _, data = JsonLoader.load_api_dict(api_dict)
        self.state_adapter.handle_hand_self(data)
        # self.state_adapter.handle_meld_kong_concealed_self(data)
    
    def start_background_thread(self):
        loop = asyncio.new_event_loop()
        
        def start_background_loop(loop):
                asyncio.set_event_loop(loop)
                loop.run_forever()    

        t = threading.Thread(target=start_background_loop, args=(loop,))
        t.start()

        return t, loop
    
    def stop_background_thread(self, t, loop):
        tasks = asyncio.all_tasks(loop)
        for task in tasks:
            task.cancel()
        # 關閉 Websocket 連線
        asyncio.run_coroutine_threadsafe(self.ws_client.close(), loop).result()
        # 停止事件迴圈
        loop.call_soon_threadsafe(loop.stop)
        # 等待 thread 結束
        t.join()
        # 關閉 event loop
        loop.close()

    def _on_update_state(self):
        raise ValueError("_on_update_state(): callback must be provided before use.")

    def register_on_update_state(self, fn):
        self._on_update_state = fn

    def register_logger(self, logger, to_console: bool):
        self.logger = logger
        self.to_console = to_console
    
