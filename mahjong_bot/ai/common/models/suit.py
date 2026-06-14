from enum import IntEnum

class Suit(IntEnum):
    萬     = 0
    筒     = 9
    條     = 18
    風     = 27  # 1風 2風 3風 4風 : 東南西北
    元     = 31  # 1元 2元 3元 : 中發白

    MANZU  = 0   # 萬子        [0,8]
    PINZU  = 9   # 筒子 (餅子) [9,17]
    SOUZU  = 18  # 索子（條子）[18,26]
    WIND   = 27  # 風牌       [27,30]
    DRAGON = 31  # 三元牌     [31,33]
    NONE_TILE = 34