from ai.common.keys import ActionType

ACTION_MAP = {
    ActionType.DISCARD:        (0, 34),   # (start, count=34)
    ActionType.CHI:            (34, 81),  # (start, count=81) *(6*3個不合法的位置) v: 0左吃 1中吃 2右吃
    ActionType.PONG:           (115, 34),
    ActionType.KONG_EXPOSED:   (149, 34),
    ActionType.KONG_CONCEALED: (183, 34),
    ActionType.KONG_ADD:       (217, 34),
    ActionType.PASS:           (251, 1),
    ActionType.HU:             (252, 1),
    ActionType.SELF_DRAW:      (253, 1),
    ActionType.ROB_KONG:       (254, 1),
}

# ACTION_MAP = {
#     ActionType.DISCARD:        (0, 0, 0, 34), # (type, variant, start, count=34)

#     # 吃牌 (左中右吃)
#     ActionType.CHI:            (1, 0, 0, 34),   # variant 0~2 → (1,0,x), (1,1,x), (1,2,x)
    
#     # 碰
#     ActionType.PONG:           (2, 0, 0, 34),

#     # 槓類
#     ActionType.KONG_EXPOSED:   (3, 0, 0, 34),
#     ActionType.KONG_CONCEALED: (3, 1, 0, 34),
#     ActionType.KONG_ADD:       (3, 2, 0, 34),

#     # PASS
#     ActionType.PASS:           (4, 0, 34, 35),

#     # 胡、自摸、搶槓
#     ActionType.HU:             (5, 0, 34, 35),
#     ActionType.SELF_DRAW:      (5, 1, 34, 35),
#     ActionType.ROB_KONG:       (5, 2, 34, 35),
# }

NUM_OF_ACTION = 255

