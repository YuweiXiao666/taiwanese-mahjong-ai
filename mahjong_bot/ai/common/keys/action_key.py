from enum import Enum

class ActionType(Enum):
    出             = (0,0)
    吃             = (1,-1)
    碰             = (2,0)
    槓             = (3,0)
    過             = (4,0)
    胡             = (5,0)

    明槓           = (3,0)
    暗槓           = (3,1)
    加槓           = (3,2)
    自摸           = (5,1)
    搶槓           = (5,2)
    放槍           = (6,0)
    流局           = (7,0)
    摸牌           = (-1,0)
    
    出牌           = (0,0)
    吃牌           = (1,-1)
    左吃           = (1,0)
    中吃           = (1,1)
    右吃           = (1,2)
    碰牌           = (2,0)
    槓牌           = (3,0)
    胡牌           = (5,0)

    DISCARD        = (0,0)   # 出
    CHI            = (1,-1)  # 吃
    CHI_LEFT       = (1,0)   # 左吃
    CHI_MIDDLE     = (1,1)   # 中吃
    CHI_RIGHT      = (1,2)   # 右吃
    PONG           = (2,0)   # 碰
    KONG_EXPOSED   = (3,0)   # 明槓
    KONG_CONCEALED = (3,1)   # 暗槓
    KONG_ADD       = (3,2)   # 加槓
    PASS           = (4,0)   # 過
    HU             = (5,0)   # 胡
    SELF_DRAW      = (5,1)   # 自摸
    ROB_KONG       = (5,2)   # 搶槓
    CHUCK          = (6,0)   # 放槍
    DRAW           = (7,0)   # 流局
    DRAW_TILE      = (-1,0)
    
    @property
    def index(self) -> int:
        return self.value[0]

    @property
    def variant(self) -> int:
        return self.value[1]