from multiprocessing.synchronize import Barrier
import copy
import asyncio
import os

import gymnasium as gym

from ai.agents import PPOAgent, RandomAgent
from ai.envs.mahjong import MahjongEnv, CustomWrapper
from ai.common.loggers import setup_logger
from ai.common.loaders import JsonLoader
from ai.common.models import Action
from ai.common.service import GameEventService


class PlayerWorker:
    def __init__(
            self,
            room_id:   int            = 1,
            player_id: int            = 1,
            agent                     = None,
            barrier:   Barrier | None = None,
            ws_url:    str            = "ws://127.0.0.1:8000/ws",
            api_url:   str            = "http://127.0.0.1:8000",
            timeout: int              = None
    ):
        self.room_id = room_id
        self.player_id = player_id
        self.agent = agent or RandomAgent()
        self.barrier = barrier
        self.event_service = GameEventService(room_id, player_id, ws_url, api_url, timeout)
        watch_list = [-1]
        self.logger = setup_logger(f"Player #{self.player_id}") if player_id in watch_list else False
        self.to_console = True if player_id in watch_list else False

        env = gym.make("gymnasium_env/MahjongEnv-v0")
        self.env = CustomWrapper(env)
        self.env.register_send_action(self.event_service.api_client.player_action)
        self.env.observation = self.event_service.state_adapter.observation

        self.event_service.register_on_update_state(self.env._on_update_state)
        self.event_service.register_logger(self.logger, self.to_console)

    def main(self):
        t, loop = self.event_service.start_background_thread()
        if self.to_console: self.logger.debug("正在嘗試連線中。")
        ws_connection = asyncio.run_coroutine_threadsafe(self.event_service.ws_client.connect(), loop)
        ws_connection.result()
        if self.to_console: self.logger.debug("連線成功！")
        game = asyncio.run_coroutine_threadsafe(self.event_service.handle_game_event(), loop)

        # 等待其他玩家後由主程式開始遊戲
        if self.to_console: self.logger.debug("正在等待其他玩家...")
        if self.barrier: self.barrier.wait()
        if self.to_console: self.logger.debug("等待完畢！")

        if self.to_console: self.logger.debug("正在等待 Env.reset()...")
        obs, info = self.env.reset()
        if self.to_console: self.logger.debug("Env.reset() 完成！")

        done = False
        while not done and not self.event_service.game_over_flag.is_set():
            if self.to_console: self.logger.debug("正在等待 agent_respond_flag...")
            self.event_service.agent_respond_flag.wait()
            self.event_service.agent_respond_flag.clear()
            if self.to_console: self.logger.debug("agent_respond_flag 等待完畢！")
            if self.event_service.game_over_flag.is_set(): break

            if self.to_console: self.logger.debug("正在等待 Env.step()...")
            obs = copy.deepcopy(self.env.observation)

            while True:
                action, logprob, state_value = self.agent.select_action(obs)

                action_type = action[0]
                variant = action[1]
                tile_type = action[2]
                action = Action.from_id(action_type, variant, tile_type)
                action_name, tile_names = action.api_format()
             
                next_obs, reward, terminated, truncated, info = self.env.step(
                    (
                        self.room_id,
                        self.player_id,
                        action_name,
                        tile_names
                    )
                )
                if self.to_console: self.logger.info(JsonLoader.dict_to_json(info))
                
                if info["api_response"]["status"] == "success":
                    done = terminated or truncated
                    
                    # 收集 遊戲過程資料 (trajectory)
                    if isinstance(self.agent, PPOAgent):
                        self.agent.buffer.add(obs, (action_type,variant,tile_type), logprob, state_value, reward, done)
                        self.logger.info(f"state = {obs}")
                        self.logger.info(f"action = {action_type, variant, tile_type}")
                        self.logger.info(f"logprob = {logprob}")
                        self.logger.info(f"state_value = {state_value}")
                        self.logger.info(f"reward = {reward}")
                        self.logger.info(f"is_terminals = {done}")

                    if self.to_console: self.logger.debug("Env.step() 完成！")
                    break
                else:
                    self.env._on_update_state()

        game.result()
        if self.to_console: self.logger.debug("遊戲結束")
        if self.to_console: self.logger.debug("正在等待背景執行緒執行完畢...")
        self.event_service.stop_background_thread(t, loop)
        if self.to_console: self.logger.debug("背景執行緒執行完畢！")

        if self.event_service.timeout_flag.is_set():
            if self.to_console: self.logger.info("等待超時！ 跳過此局")
            if isinstance(self.agent, PPOAgent): self.agent.reset()
        else:
            if isinstance(self.agent, PPOAgent):
                self.logger.debug("等待 PPO 更新參數...")
                self.agent.update()
                self.logger.debug("PPO 參數更新完成！")

        if self.to_console: self.logger.debug("Worker 執行完畢！")
        return getattr(self.agent, "buffer", None)


    @staticmethod
    def run(pid, agent_name, queue, barrier, timeout):
        if agent_name == "PPO":
            agent = PPOAgent() 
            file_path = PPOAgent.directory + "PPO.pth"
            if os.path.exists(file_path): agent.load(PPOAgent.directory + "PPO")
        else:
            agent = None
        while True:
            room_id = queue.get()
            print("room_id",room_id)
            if room_id is None: break
            worker = PlayerWorker(room_id=room_id, player_id=pid, barrier=barrier, agent=agent, timeout=timeout)
            worker.main()
        

    