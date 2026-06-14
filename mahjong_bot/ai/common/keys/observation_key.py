from enum import Enum

class ObservationKey(str, Enum):
    
    # 回合資訊
    ROUND_INFO = "round_info"
    # ----------------------------------------------------
    # 場風     (one hot)
    # 剩餘牌數 (需正規化)
    # ----------------------------------------------------
    ROUND_WIND   = "round_wind"
    REMAIN_TILES = "remain_tiles"
    
    ROUND_N      = "round_n" # 巡數 (已棄用)

    # 公開資訊
    PUBLIC_INFO = "public_info"
    # ----------------------------------------------------
    # 最後打出的牌
    # 河面     (需正規化)
    # 吃       (需正規化)
    # 碰
    # 槓
    # 暗槓計數 (需正規化)
    # ----------------------------------------------------  
    LAST_PLAYED_TILE          = "last_played_tile"
    DISCARDS                  = "discards"
    MELD_CHI                  = "meld_chi"
    MELD_PONG                 = "meld_pong"
    MELD_KONG_EXPOSED         = "meld_kong_exposed"
    MELD_KONG_CONCEALED_COUNT = "meld_kong_concealed_count"

    FLOWER_TILES = "flower_tiles" # 花牌 (已棄用)
    
    # 當前玩家資訊
    PLAYER_VIEW = "player_view"
    # ----------------------------------------------------
    # 自風     (one hot)
    # 分數     (需正規化)
    # 自家暗槓
    # 自家手牌 (需正規化)
    # 動作遮罩
    # ----------------------------------------------------
    WIND_SELF                = "wind_self"
    SCORE_SELF               = "score_self"
    MELD_KONG_CONCEALED_SELF = "meld_kong_concealed_self"
    HAND_SELF                = "hand_self"
    ACTION_MASK              = "action_mask"
    
    # 結果資訊
    RESULT = "result"
    # ----------------------------------------------------
    # 胡玩家風位   (one hot)
    # 放槍玩家風位 (one hot)
    # 流局
    # ----------------------------------------------------
    WIN_FLAG = "win_flag"
    CHUCK_FLAG = "chuck_flag"
    DRAW_FLAG = "draw_flag"
