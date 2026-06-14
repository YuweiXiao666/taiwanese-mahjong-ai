import numpy as np
import copy

from ai.common.keys import ObservationKey as OBSKey


class GameState:
    def __init__(self):

        # 回合資訊
        # ----------------------------------------------------
        # 場風     (one hot)
        # 剩餘牌數 (需正規化)
        # ----------------------------------------------------
        self.round_info = {
            OBSKey.ROUND_WIND.value:   np.zeros(shape=(4,), dtype=np.int8),
            OBSKey.REMAIN_TILES.value: np.zeros(shape=(1,), dtype=np.float32)
        }

        # 公開資訊
        # ----------------------------------------------------
        # 最後打出的牌
        # 河面     (需正規化)
        # 吃       (需正規化)
        # 碰
        # 槓
        # 暗槓計數 (需正規化)
        # ----------------------------------------------------
        self.public_info = {
            OBSKey.LAST_PLAYED_TILE.value:          np.zeros(shape=(1, 34), dtype=np.int8),
            OBSKey.DISCARDS.value:                  np.zeros(shape=(4, 34), dtype=np.float32),
            OBSKey.MELD_CHI.value:                  np.zeros(shape=(4, 34), dtype=np.float32),
            OBSKey.MELD_PONG.value:                 np.zeros(shape=(4, 34), dtype=np.int8),
            OBSKey.MELD_KONG_EXPOSED.value:         np.zeros(shape=(4, 34), dtype=np.int8),
            OBSKey.MELD_KONG_CONCEALED_COUNT.value: np.zeros(shape=(4), dtype=np.float32)
        }
        
        # 當前玩家資訊
        # ----------------------------------------------------
        # 自風     (one hot)
        # 分數     (需正規化)
        # 自家暗槓
        # 自家手牌 (需正規化)
        # 動作遮罩
        # ----------------------------------------------------
        self.player_view = {
            OBSKey.WIND_SELF.value:                np.zeros(shape=(4,), dtype=np.int8),
            OBSKey.SCORE_SELF.value:               np.zeros(shape=(1,), dtype=np.float32),
            OBSKey.MELD_KONG_CONCEALED_SELF.value: np.zeros(shape=(1, 34), dtype=np.int8),
            OBSKey.HAND_SELF.value:                np.zeros(shape=(1, 34), dtype=np.float32),
            OBSKey.ACTION_MASK.value:              np.zeros(shape=(6, 3, 35), dtype=np.int8)
        }
        
        # 結果資訊
        # ----------------------------------------------------
        # 胡玩家風位 
        # 放槍玩家風位
        # 流局
        # ----------------------------------------------------
        self.result = {
            OBSKey.WIN_FLAG.value:   np.zeros(shape=(4,), dtype=np.int8),
            OBSKey.CHUCK_FLAG.value: np.zeros(shape=(4,), dtype=np.int8),
            OBSKey.DRAW_FLAG.value:  np.zeros(shape=(1,), dtype=np.int8)
        }

    def to_dict(self) -> dict[str, np.ndarray]:
        return {
            OBSKey.ROUND_INFO.value:  self.round_info,
            OBSKey.PUBLIC_INFO.value: self.public_info,
            OBSKey.PLAYER_VIEW.value: self.player_view,
            OBSKey.RESULT.value:      self.result
        }

    def set(self, key: str, value: int | list[int] | float | list[float]) -> None:
        for section in [self.round_info, self.public_info, self.player_view, self.result]:
            if key in section:
                data_type = section[key].dtype
                value = np.array(value,dtype=data_type)
                if value.shape == () and section[key].shape == (1,):
                    value = np.array([value], dtype=data_type)
                elif value.shape != section[key].shape:
                    raise ValueError(f"Shape mismatch for {key}: expected {section[key].shape}, got {value.shape}")
                section[key] = value
                return
        raise KeyError(f"{key} not found in any GameState section.")
    
    def get(self, key: str):
        for section in [self.round_info, self.public_info, self.player_view, self.result]:
            if key in section:
                value = section[key]
                return value.tolist()
        raise KeyError(f"{key} not found in any GameState section.")