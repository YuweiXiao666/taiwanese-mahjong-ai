from models.melds._same_tile import _SameTile
from models.tiles import Tile
from typing import Literal

# 對子（兩張相同牌）
class Pair(_SameTile):
    size: Literal[2] = 2

    def __init__(self, tiles: list[Tile]):
        super().__init__(tiles)
        self._validate()

    def __str__(self):
        tile_strs = ", ".join(str(t) for t in self.tiles)
        return f"對子: [{tile_strs}]"