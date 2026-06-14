from models.melds._same_tile import _SameTile
from models.tiles import Tile
from core.enums import KongType

from typing import Literal, TYPE_CHECKING
if TYPE_CHECKING:
    from models.melds.kong import Kong


# 刻子（三張相同牌）
class Pong(_SameTile):
    size: Literal[3] = 3

    def __init__(self, tiles: list[Tile]):
        super().__init__(tiles)
        self._validate()

    def __str__(self):
        return f"刻子: [{', '.join(str(t) for t in self.tiles)}]"

    def to_kong(self) -> "Kong":
        """將此刻子與新牌組合轉為明槓。

        Args:
            extra_tile (Tile): 新增的第四張牌。

        Returns:
            Kong: 轉換後的槓子。
        """
        from models.melds.kong import Kong
        return Kong(self.tiles + [self.tiles[0]], KongType.ADDED)