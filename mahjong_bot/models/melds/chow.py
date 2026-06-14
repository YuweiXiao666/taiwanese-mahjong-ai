from models.melds.meld import Meld
from models.tiles import Tile
from core.enums import TileType

# 順子（三張連續數牌）
class Chow(Meld):
    def __init__(self, tiles: list[Tile]):
        super().__init__(tiles)
        self._validate()

    def __str__(self):
        tile_strs = ", ".join(str(t) for t in self.tiles)
        return f"順子: [{tile_strs}]"

    def _validate(self) -> None:
        if len(self.tiles) != 3:
            raise ValueError("順子必須是三張牌")

        self._check_type()
        if self.tiles[0].type not in TileType.suited():
            raise ValueError("順子只能由數牌（萬、筒、條）組成")

        self._check_rank(continuous=True)