from typing import Optional
from collections import OrderedDict

import threading
import gymnasium as gym
import numpy as np
import numpy.typing as npt

from ai.common.keys import ObservationKey as OBSKey

class MahjongEnv(gym.Env):

    def __init__(self):

        observation_space = OrderedDict({
            # 回合資訊
            # ----------------------------------------------------
            # 場風     (one hot)
            # 剩餘牌數 (需正規化)
            # ----------------------------------------------------
            OBSKey.ROUND_INFO.value: gym.spaces.Dict(OrderedDict({
                OBSKey.ROUND_WIND.value:   gym.spaces.Box(low=0, high=1, shape=(4,), dtype=np.int8),
                OBSKey.REMAIN_TILES.value: gym.spaces.Box(low=0, high=1, shape=(1,), dtype=np.float32),
            })),

            # 公開資訊
            # ----------------------------------------------------
            # 最後打出的牌
            # 河面     (需正規化)
            # 吃       (需正規化)
            # 碰
            # 槓
            # 暗槓計數 (需正規化)
            # ----------------------------------------------------
            OBSKey.PUBLIC_INFO.value: gym.spaces.Dict(OrderedDict({
                OBSKey.LAST_PLAYED_TILE.value:          gym.spaces.Box(low=0, high=1, shape=(1, 34), dtype=np.int8),
                OBSKey.DISCARDS.value:                  gym.spaces.Box(low=0, high=1, shape=(4, 34), dtype=np.float32),
                OBSKey.MELD_CHI.value:                  gym.spaces.Box(low=0, high=1, shape=(4, 34), dtype=np.float32),
                OBSKey.MELD_PONG.value:                 gym.spaces.Box(low=0, high=1, shape=(4, 34), dtype=np.int8),
                OBSKey.MELD_KONG_EXPOSED.value:         gym.spaces.Box(low=0, high=1, shape=(4, 34), dtype=np.int8),
                OBSKey.MELD_KONG_CONCEALED_COUNT.value: gym.spaces.Box(low=0, high=1, shape=(4,),     dtype=np.float32),
            })),

            # 當前玩家資訊
            # ----------------------------------------------------
            # 自風     (one hot)
            # 分數     (需正規化)
            # 自家暗槓
            # 自家手牌 (需正規化)
            # 動作遮罩
            # ----------------------------------------------------
            OBSKey.PLAYER_VIEW.value: gym.spaces.Dict(OrderedDict({
                OBSKey.WIND_SELF.value:                gym.spaces.Box(low=0, high=1, shape=(4,),    dtype=np.int8),
                OBSKey.SCORE_SELF.value:               gym.spaces.Box(low=0, high=1, shape=(1,),    dtype=np.float32),
                OBSKey.MELD_KONG_CONCEALED_SELF.value: gym.spaces.Box(low=0, high=1, shape=(1, 34), dtype=np.int8),
                OBSKey.HAND_SELF.value:                gym.spaces.Box(low=0, high=1, shape=(1, 34), dtype=np.float32),
                OBSKey.ACTION_MASK.value:              gym.spaces.Box(low=0, high=1, shape=(6, 3, 35), dtype=np.int8),
            })),

            # 結果資訊
            # ----------------------------------------------------
            # 胡玩家風位   (one hot)
            # 放槍玩家風位 (one hot)
            # 流局
            # ----------------------------------------------------
            OBSKey.RESULT.value: gym.spaces.Dict(OrderedDict({
                OBSKey.WWIN_FLAG.value if hasattr(OBSKey, 'WWIN_FLAG') else OBSKey.WIN_FLAG.value:
                    gym.spaces.Box(low=0, high=1, shape=(4,), dtype=np.int8),
                OBSKey.CHUCK_FLAG.value:
                    gym.spaces.Box(low=0, high=1, shape=(4,), dtype=np.int8),
                OBSKey.DRAW_FLAG.value:
                    gym.spaces.Box(low=0, high=1, shape=(1,), dtype=np.int8),
            })),
        })
        self.observation_space = gym.spaces.Dict(observation_space)
        self.action_space = gym.spaces.Box(
            low=0, high=1, shape=(6, 3, 35), dtype=np.int8
        )

        self.update_state = threading.Event()
        self.time_out = None
        self.api_response = None
        self.send_action_function = None  # callback
        self.observation_function = None  # callback

    @property
    def observation(self):
        return self.observation_function or {}

    @property
    def info(self):
        return {
            "api_response": self.api_response
        }
    
    @observation.setter
    def observation(self, fn):
        self.observation_function = fn

    def register_send_action(self, fn):
        self.send_action_function = fn
    
    def _on_update_state(self):
        self.update_state.set()

    def reset(self, seed: Optional[int] = None, options: Optional[dict] = None):
        """Start a new episode.

        Args:
            seed: Random seed for reproducible episodes
            options: Additional configuration

        Returns:
            tuple: (observation, info) for the initial state
        """
        # IMPORTANT: Must call this first to seed the random number generator
        super().reset(seed=seed)

        if not self.update_state.wait(timeout=self.time_out):
            raise TimeoutError("Timeout: No update received.")
        self.update_state.clear()

        return self.observation, self.info

    def step(self, action: tuple[int, int, str, str | list[str]]):
        # def player_action(self, room_id, player_id, action, tile=None):
        #     """
        #     發送玩家動作到後端。
        #     :param room_id: 房間ID
        #     :param player_id: 玩家ID
        #     :param action: 動作名稱（如 '出', '吃', '碰', '槓', '胡' 等）
        #     :param tile: (可選) 出牌、槓等動作的牌（如 '1萬'）
        #     """
        room_id = action[0]
        player_id = action[1]
        action_name = action[2]
        tile_names = action[3]
        self.api_response = self.send_action_function(room_id,player_id,action_name,tile_names)
       
        # 等待伺服器更新
        if not self.update_state.wait(timeout=self.time_out):
            raise TimeoutError("Timeout: No update received.")
        self.update_state.clear()
        
        obs = self.observation
        reward = 0
        # reward = obs.reward
        info = self.info
        terminated = False # 自然結束
        truncated = False  # 因外部因素被強制中斷，例如時間步數（time limit）過長
        
        return obs, reward, terminated, truncated, info

# Register the environment
gym.register(
    id="gymnasium_env/MahjongEnv-v0",
    entry_point=MahjongEnv,
    max_episode_steps=500,  # Prevent infinite episodes
)