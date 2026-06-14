from models.tiles import Tile
from core.enums import TileType

# 牌組基類
class Meld:
    def __init__(self, tiles: list[Tile]):
        self.tiles: list[Tile] = sorted(tiles)

    def __eq__(self, other):
        if not isinstance(other, Meld):
            return False
        return self.tiles == other.tiles

    def __repr__(self):
        return f"|{" ".join(str(t) for t in self.tiles)}|"

    def __str__(self):
        tile_strs = ", ".join(str(t) for t in self.tiles)
        return f"牌組: [{tile_strs}]"

    def _check_type(self) -> None:
        """可共用的檢查：所有牌是否為同一花色"""
        suits = {t.type for t in self.tiles}
        if len(suits) != 1:
            raise ValueError("牌必須為同一花色")

    def _check_rank(self, continuous: bool = False) -> None:
        """檢查牌的數字是否一致或連號"""
        ranks = [t.rank for t in self.tiles]
        if continuous:
            ranks.sort()
            expected = list(range(ranks[0], ranks[0] + len(ranks)))
            if ranks != expected:
                raise ValueError("牌的數字不是連號")
        else:
            if len(set(ranks)) != 1:
                raise ValueError("牌的數字不一致")

    def get_tiles(self, exclude_tile: Tile = None) -> list[Tile]:
        """取得牌組中的牌，若傳入 exclude_tile，則排除該牌。"""
        if exclude_tile:
            tiles = self.tiles[:]
            tiles.remove(exclude_tile)
            return tiles
        return self.tiles

    def is_chow(self) -> bool:
        """判斷是否為順子（吃）"""
        return not (self.is_pong() or self.is_kong())

    def is_pong(self) -> bool:
        """判斷是否為刻子（碰）"""
        return len(self.tiles) == 3 and len(set(self.tiles)) == 1

    def is_kong(self) -> bool:
        """判斷是否為槓子（槓）"""
        return len(self.tiles) == 4 and len(set(self.tiles)) == 1