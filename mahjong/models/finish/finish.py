from core.enums import WinType

class Finish:
    def __init__(self, win_type: WinType):
        self.win_type: WinType = win_type  # 0: 無, 1: 自摸, 2: 胡牌