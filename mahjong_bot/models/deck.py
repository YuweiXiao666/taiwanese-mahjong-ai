import random

from models.tiles import *
from core.enums import TileType

DECK_TILES = ([TileFactory.create(rank, suit) for suit in TileType.suited() for rank in range(1,10)] + \
            [TileFactory.create(rank, TileType.WINDS) for rank in range(1,5)] + \
            [TileFactory.create(rank, TileType.DRAGONS) for rank in range(1,4)]) * 4
            # [TileFactory.create(rank, suit) for suit in TileType.bonus() for rank in range(1,5)]

class Deck:
    def __init__(self):
        self.tiles: list[Tile] = self._create_shuffle_tiles()

    def __str__(self):
        s = ""
        for i in range(0, len(self.tiles), 10):
            s += f"{i+1:3d}: | " + " | ".join(map(str, self.tiles[i:i+10])) + " |\n"
        return s[:-1]

    def _create_tiles(self) -> list[Tile]:
        """建立完整的麻將牌組"""
        return DECK_TILES[:]

    def _shuffle(self) -> None:
        """洗牌"""
        random.shuffle(self.tiles)

    def _create_shuffle_tiles(self) -> list[Tile]:
        """建立洗牌後的麻將牌組"""
        self.tiles = self._create_tiles()
        self._shuffle()
        return self.tiles

    def draw_first_tile(self, n=1) -> Tile | list[Tile] | None:
        """從牌堆中取出前 n 張牌"""
        if n == 1:
            return self.tiles.pop(0)
        elif self.tiles:
            return [self.tiles.pop(0) for _ in range(n)]
        else:
            return None

    def draw_last_tile(self) -> Tile | None:
        """從牌堆中取出最後一張牌"""
        if self.tiles:
            return self.tiles.pop(-1)
        else:
            return None

    def draw_last_tile(self) -> Tile | None:
        """從牌堆中取出最後一張牌"""
        if self.tiles:
            return self.tiles.pop()
        else:
            return None

    def is_draw_game(self, n=16) -> bool:
        """檢查牌堆是否剩下 n 張或更少"""
        return len(self.tiles) <= n