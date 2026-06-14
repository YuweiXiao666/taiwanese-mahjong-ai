from collections import Counter
from models.tiles import Tile

class TaiChecker:
    @classmethod
    def _can_divide_to_sequence_only(cls, tiles: list[Tile]) -> bool:
        """
        判斷是否能將 tiles 完整拆為順子。
        """
        tiles = sorted(tiles)
        counter = Counter(tiles)

        while tiles:
            tile = tiles[0]
            if not tile.is_suited() or tile.rank > 7:
                return False
            t2 = Tile(tile.rank + 1, tile.type)
            t3 = Tile(tile.rank + 2, tile.type)
            if counter[t2] == 0 or counter[t3] == 0:
                return False

            # 成功拆出一組順子
            counter[tile] -= 1
            counter[t2] -= 1
            counter[t3] -= 1
            for t in [tile, t2, t3]:
                if counter[t] == 0:
                    tiles.remove(t)
        return True

    @classmethod
    def is_all_sequence_win(cls, tiles: list[Tile]) -> bool:
        """
        判斷是否為 順子+1對 組成。

        Args:
            tiles (list[Tile]): 目前手上的牌

        Returns:
            bool: 如果手牌全是 順子+1將 組成則回傳 True，否則回傳 False。
        """

        tiles = sorted(tiles)
        counter = Counter(tiles)

        # 嘗試選一個將
        for tile, count in counter.items():
            if count >= 2:
                remaining = tiles.copy()
                remaining.remove(tile)
                remaining.remove(tile)
                if cls._can_divide_to_sequence_only(remaining):
                    return True
        return False

    @classmethod
    def _max_concealed_triplets(cls, tiles: list[Tile]) -> int:
        """
        回傳 tiles 中最多可以拆出幾組「暗刻」(三張相同)，會自動避開組順子的情況。
        """
        if not tiles:
            return 0

        tiles = sorted(tiles)
        counter = Counter(tiles)
        max_triplets = 0

        for i, tile in enumerate(tiles):
            # 優先拆刻子
            if counter[tile] >= 3:
                new_tiles = tiles.copy()
                for _ in range(3):
                    new_tiles.remove(tile)
                triplets = 1 + cls._max_concealed_triplets(new_tiles)
                max_triplets = max(max_triplets, triplets)

            # 拆順子（避免這個牌誤判為刻子）
            if tile.is_suited() and tile.rank <= 7:
                t2 = Tile(tile.rank + 1, tile.type)
                t3 = Tile(tile.rank + 2, tile.type)
                if t2 in tiles and t3 in tiles:
                    new_tiles = tiles.copy()
                    new_tiles.remove(tile)
                    new_tiles.remove(t2)
                    new_tiles.remove(t3)
                    triplets = cls._max_concealed_triplets(new_tiles)
                    max_triplets = max(max_triplets, triplets)
            break  # 只用第一張牌開始拆解，避免重複
        return max_triplets

    @classmethod
    def count_concealed_triplets(cls, tiles: list[Tile]) -> int:
        """
        嘗試所有將牌組合方式，回傳最多可組成的暗刻數（未副露）。

        Args:
            tiles (list[Tile]): 17 張手牌（16 手牌 + 1 摸牌）

        Returns:
            int: 最多能構成的暗刻數
        """
        max_triplets = 0
        counter = Counter(tiles)
        triplets = 0
        for tile, count in counter.items():
            if count >= 2:
                remaining = tiles.copy()
                remaining.remove(tile)
                remaining.remove(tile)
                triplets = cls._max_concealed_triplets(remaining)
                max_triplets = max(max_triplets, triplets)
        return triplets