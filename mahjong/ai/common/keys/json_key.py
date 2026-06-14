from enum import Enum, IntEnum


class WSEventType(str, Enum):
    GAME_START           = "遊戲開始"

    PLAYER_DISCARD_PHASE = "輪到你出牌"

    # 適用情況: [
    #       其他玩家出牌,
    #       其他玩家鳴牌,
    #       系統問你要不要鳴牌
    # ]
    PLAYER_ACTION_PHASE  = "取得玩家動作結果"

    # 適用情況: [
    #     正常輪到下一位玩家時,
    #     有人可以鳴牌卻喊過,
    # ]
    NEXT_PLAYER_TURN     = "輪到下一位玩家"
    GAME_OVER            = "遊戲結束"

class APIMessageType(str, Enum):
    GAME_INFORMATION     = "遊戲資訊取得成功"
    PLAYER_INFORMATION   = "玩家資訊取得成功"

class JsonKey(str, Enum):
    PLAYER_ID         = "玩家ID"
    EXECUTED_ACTION   = "已執行動作"
    AVAILABLE_ACTIONS = "可執行動作"
    ACTION_OPTIONS    = "可選動作"
    CHOICES           = "選項"
    ACTION            = "動作"
    TILE              = "牌"
    
    ROUND_WIND        = "場風"
    ROUND_N           = "巡數"
    DISCARDS          = "河面"
    
    PLAYERS_INFO      = "玩家資訊"
    WIND_SELF            = "自風"
    FLOWER_TILES         = "花牌"
    MELDS                = "鳴牌"
    KONG_CONCEALED       = "暗槓"
    KONG_CONCEALED_COUNT = "暗槓數量"
    HAND_SELF            = "手牌"

    LAST_PLAYED_TILE     = "最後打出的牌"

class Wind(IntEnum):
    東 = 0
    南 = 1
    西 = 2
    北 = 3

    EAST  = 0
    SOUTH = 1
    WEST  = 2
    NORTH = 3

    def onehot(self) -> list[int]:
        array = [0,0,0,0]
        array[self.value] = 1

        return array
    
