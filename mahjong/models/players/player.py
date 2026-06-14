from models.tiles import Tile, BonusTile
from models.melds import Meld, Pong
from core.enums import WindType

class Player:
    def __init__(self, wind: int, id: int = 0):
        self.id: int = id
        self.wind: int = wind
        self.hand: list[Tile] = []
        self.bonus: list[BonusTile] = []
        self.melds: list[Meld] = []
        self.melds_2: list[Meld] = [] # 暗槓

    def __repr__(self):
        return f"{self.get_wind_type().value}風"

    def __str__(self):
        s = (
            f"Wind: {self.wind} "
            f"手牌: {sorted(self.hand)}({len(self.hand)})\t"
            f"鳴牌: {self.get_melds()}\t花: {self.bonus}"
        )
        return s

    def to_dict(self):
        return {
            "玩家ID": self.id,
            "自風": self.get_wind_type().value,
            "手牌": [str(t) for t in self.hand],
            "鳴牌": [str(m) for m in self.melds],
            "花牌": [str(b) for b in self.bonus],
        }

    def remove_hand(self, tiles: Tile | list[Tile]) -> None:
        """移除手牌中的單張或多張牌"""
        if isinstance(tiles, list):
            for tile in tiles:
                if tile in self.hand:
                    self.hand.remove(tile)
        else:
            if tiles in self.hand:
                self.hand.remove(tiles)

    def get_melds(self, exclude_concealed: bool = False) -> list[Meld]:
        """取得玩家的鳴牌（可選擇是否排除暗槓）

        Args:
            exclude_concealed (bool): 若為 True，將排除暗槓。

        Returns:
            list[Meld]: 鳴牌清單
        """
        if exclude_concealed:
            return [m for m in self.melds if not (m.is_kong() and m.is_concealed())]
        return self.melds

    def get_melds_2(self) -> list[Meld]:
        """取得玩家的暗槓

        Returns:
            list[Meld]: 暗槓清單
        """
        return self.melds_2

    def rotate_wind(self) -> None:
        """風位順時針輪替"""
        self.wind = (self.wind + 1) % 4

    def get_wind_type(self) -> WindType:
        """取得目前風位對應的 WindType"""
        return list(WindType)[self.wind]

    def find_pong(self, tile: Tile) -> Pong:
        """找出指定牌的碰牌組（用於轉成加槓）"""
        for meld in self.melds:
            if meld.is_pong() and meld.tiles[0] == tile:
                return meld
        return None