from models.tiles import Tile, TileFactory
from models.melds import Meld, MeldFactory
from core.enums import KongType

TILEC = TileFactory.create
MELDC = MeldFactory.create

class MeldChecker:
    @staticmethod
    def has_sequence(hand: list[Tile], tile: Tile) -> list[Meld]:
        """
        檢查是否可以吃（組成順子）。

        Args:
            hand (list[Tile]): 目前手上的牌。
            tile (Tile): 嘗試吃的牌。

        Returns:
            list[list[Tile]]: 可行的順子列表。
        """
        if tile is None or not tile.is_suited(): return []

        chow_sets = []
        ranks = [t.rank for t in hand if t.type == tile.type]

        # 判斷是否能與打出的牌組成順子
        if tile.rank - 2 in ranks and tile.rank - 1 in ranks:
            chow_sets.append(MELDC([TILEC(tile.rank - 2, tile.type), TILEC(tile.rank - 1, tile.type), tile]))
        if tile.rank - 1 in ranks and tile.rank + 1 in ranks:
            chow_sets.append(MELDC([TILEC(tile.rank - 1, tile.type), tile, TILEC(tile.rank + 1, tile.type)]))
        if tile.rank + 1 in ranks and tile.rank + 2 in ranks:
            chow_sets.append(MELDC([tile, TILEC(tile.rank + 1, tile.type), TILEC(tile.rank + 2, tile.type)]))
        return chow_sets

    @staticmethod
    def has_triplet(hand: list[Tile], tile: Tile) -> list[Meld]:
        """
        檢查是否可以碰（組成刻子）。

        Args:
            hand (list[Tile]): 目前手上的牌。
            tile (Tile): 嘗試碰的牌。

        Returns:
            list[Tile]: 如果能碰，回傳三張相同的牌，否則回傳空列表。
        """
        return [MELDC([tile] * 3)] if hand.count(tile) >= 2 else []

    @staticmethod
    def has_quadruplet(hand: list[Tile], tile: Tile = None, melds: list[Meld] = []) -> list[Meld]:
        """
        檢查是否可以槓（組成槓子）。

        Args:
            hand (list[Tile]): 目前手上的牌。
            tile (Tile): 嘗試槓的牌。

        Returns:
            list[Tile]: 如果能槓，回傳四張相同的牌，否則回傳空列表。
        """
        # 明槓
        if tile:
            return [MELDC([tile] * 4)] if hand.count(tile) >= 3 else []
        kong_options = []
        # 暗槓
        for t in set(hand):
            if hand.count(t) >= 4:
                kong_options.append(MELDC([t] * 4, KongType.CONCEALED))
        # 加槓
        for meld in melds:
            if meld.is_pong():
                tile = meld.get_tiles()[0]
                if tile in hand:
                    kong_options.append((meld.to_kong()))
        return kong_options