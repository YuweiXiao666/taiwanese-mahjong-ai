from ai.common.keys import ObservationKey as OBSKey
from ai.common.keys import JsonKey, Wind, ActionType
from ai.common.models import GameState, Tile, Action

from .aciton_adapter import ActionAdapter


class GameStateAdapter:
    def __init__(self):
        self.aciton_adapter = ActionAdapter()
        self.game_state = GameState()
        self.player_wind_map = None
    
    @property
    def observation(self) -> dict:
        return self.game_state.to_dict()
    
    def handle_game_start(self, data: dict) -> None:
        
        # 回合資訊
        self.handle_round_wind(data)                      # 設定場風
        self.game_state.set(OBSKey.REMAIN_TILES.value, 1) # 設定剩餘牌數
        self.decrease_remain_tiles()

        self.handle_player_wind_map(data)                 # 設定玩家風位表
        return
    

    def handle_phase(self, data: dict) -> bool:
        """
            Return:
                available_action_flag (bool)
        """
        # executed_actions (list): 來自 JSON 的 "已執行動作" 欄位
        executed_actions = data.get(JsonKey.EXECUTED_ACTION)

        # available_actions (dict): 來自 JSON 的 "可執行動作" 欄位 (包括 "可選動作" 與 "選項")
        available_actions = data.get(JsonKey.AVAILABLE_ACTIONS)

        self.aciton_adapter.adapt_executed_actions(executed_actions)
        self.aciton_adapter.adapt_available_actions(available_actions)
        self.handle_action_mask() # 設定動作遮罩

        if self.aciton_adapter.available_actions:
            return True
        else:
            return False
    
    # 玩家風位表
    def handle_player_wind_map(self, data: dict) -> None:
        players_info = data.get(JsonKey.PLAYERS_INFO)
        player_wind_map = {}
        for player_info in players_info:
            player_id = player_info.get(JsonKey.PLAYER_ID) # player_id (int): 玩家ID
            wind_id = player_info.get(JsonKey.WIND_SELF)   # wind_id (str):   玩家風位
            wind_id = Wind[wind_id].value                  # wind_id (int):   玩家風位
            player_wind_map[player_id] = wind_id
        self.player_wind_map = player_wind_map
    
    # 回合資訊
    # ----------------------------------------------------
    # 場風     (one hot)
    # 剩餘牌數 (需正規化)
    # ----------------------------------------------------
    def handle_round_wind(self, data:dict) -> None:
        """
            資料來源:
                game_start (Websocket)
        """
        round_wind = data.get(JsonKey.ROUND_WIND) # str
        round_wind = Wind[round_wind].onehot()    # list[int]
        self.game_state.set(OBSKey.ROUND_WIND.value,round_wind)
    
    def decrease_remain_tiles(self) -> None:
        remain_tiles = self.game_state.get(OBSKey.REMAIN_TILES.value)[0]
        remain_tiles = int(round(remain_tiles * 72))
        remain_tiles = max(remain_tiles - 1, 0)
        remain_tiles = remain_tiles / 72.0
        self.game_state.set(OBSKey.REMAIN_TILES.value, remain_tiles)
    
    # 公開資訊
    # ----------------------------------------------------
    # 最後打出的牌
    # 河面     (需正規化)
    # 吃       (需正規化)
    # 碰
    # 槓
    # 暗槓計數 (需正規化)
    # ----------------------------------------------------
    def handle_last_played_tile(self, data) -> None:
        """
            資料來源:
                public_Information (REST_API)
        """
        array = [0 for _ in range(34)]
        last_played_tile = data.get(JsonKey.LAST_PLAYED_TILE)
        last_played_tile = Tile.from_str(last_played_tile)
        if last_played_tile.type < 35:
            array[last_played_tile.type] = 1
        self.game_state.set(OBSKey.LAST_PLAYED_TILE,array)
    
    def handle_discards(self, data: dict) -> None:
        """
            資料來源:
                public_Information (REST_API)
            
            備註:
                需要先設定 player_wind_map(玩家風位表)
        """
        discards = data.get(JsonKey.DISCARDS)
        array = [[0.0]*34 for _ in range(4)]
        for discard in discards:
            player_id = discard.get(JsonKey.PLAYER_ID)
            tile_name = discard.get(JsonKey.TILE)
            wind_id = self.player_wind_map[player_id]
            tile = Tile.from_str(tile_name)
            array[wind_id][tile.type] += 0.25
        self.game_state.set(OBSKey.DISCARDS, array)
    
    def handle_meld_chi(self, data: dict) -> None:
        pass

    def handle_meld_pong(self, data: dict) -> None:
        pass

    def handle_meld_kong_exposed(self, data: dict) -> None:
        pass

    def handle_meld_kong_concealed_count(self, data: dict) -> None:
        pass

    def handle_meld(self, data: dict) -> None:
        """
            資料來源:
                public_Information (REST_API)
        """
        meld_pong = [[0 for _ in range(34)] for _ in range(4)]
        meld_chi  = [[0.0 for _ in range(34)] for _ in range(4)]
        meld_kong_exposed = [[0 for _ in range(34)] for _ in range(4)]
        meld_kong_concealed_count = [0.0 for _ in range(4)]
        players_info = data.get(JsonKey.PLAYERS_INFO)
        for player_info in players_info:
            wind_id = player_info.get(JsonKey.WIND_SELF) # wind_id (str): 風位
            wind_id = Wind[wind_id].value                # wind_id (int): 風位
            count = player_info.get(JsonKey.KONG_CONCEALED_COUNT.value)
            melds = player_info.get(JsonKey.MELDS)

            for meld_tiles in melds:
                action = Action.from_str_list(meld_tiles)
                match action.type:
                    case ActionType.CHI:
                        for tile in action.tiles:
                            meld_chi[wind_id][tile.type] += 0.25
                    case ActionType.PONG:
                        idx = action.tiles.type
                        meld_pong[wind_id][idx] = 1
                    case ActionType.KONG_EXPOSED:
                        idx = action.tiles.type
                        meld_kong_exposed[wind_id][idx] = 1
            meld_kong_concealed_count[wind_id] = count
        
        self.game_state.set(OBSKey.MELD_CHI,meld_chi)
        self.game_state.set(OBSKey.MELD_PONG,meld_pong)
        self.game_state.set(OBSKey.MELD_KONG_EXPOSED,meld_kong_exposed)
        self.game_state.set(OBSKey.MELD_KONG_CONCEALED_COUNT,meld_kong_concealed_count)
    
    # 當前玩家資訊
    # ----------------------------------------------------
    # 自風     (one hot)
    # 分數     (需正規化)
    # 自家暗槓
    # 自家手牌 (需正規化)
    # 動作遮罩
    # ----------------------------------------------------
    def handle_wind_self(self, data: dict, player_id: int) -> None:
        """
            資料來源:
                public_Information (REST_API)
        """
        players_info = data.get(JsonKey.PLAYERS_INFO)
        for player_info in players_info:
            if player_info.get(JsonKey.PLAYER_ID) == player_id:
                wind_self = player_info.get(JsonKey.WIND_SELF) # wind_self (str):       自風
                wind_self = Wind[wind_self].onehot()           # wind_self (list[int]): 自風 (one hot)
        self.game_state.set(OBSKey.WIND_SELF, wind_self)
    
    def handle_score_self(self, data: dict) -> None:
        pass

    def handle_meld_kong_concealed_self(self, data: dict) -> None:
        pass
    
    def handle_hand_self(self, data: dict) -> None:
        hand_self = data.get(JsonKey.HAND_SELF)     # hand_self (list[str]): 玩家手牌
        array =  [[0.0] * 34]
        for tile_names in hand_self:
            tile = Tile.from_str(tile_names)
            array[0][tile.type] += 0.25
        self.game_state.set(OBSKey.HAND_SELF, array)
    
    def handle_action_mask(self) -> None:
        action_mask = self.aciton_adapter.action_mask
        self.game_state.set(OBSKey.ACTION_MASK,action_mask)

    # 結果資訊
    # ----------------------------------------------------
    # 胡玩家風位 
    # 放槍玩家風位
    # 流局
    # ----------------------------------------------------

    def handle_win_flag(self, data: dict) -> None:
        pass

    def handle_chuck_flag(self, data: dict) -> None:
        pass

    def handle_draw_flag(self, data: dict) -> None:
        pass
    

    




