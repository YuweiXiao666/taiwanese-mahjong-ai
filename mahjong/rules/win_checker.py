from models.tiles import Tile
from models.deck import DECK_TILES

class WinChecker:
    @classmethod
    def can_form_melds(cls, tiles: list[Tile]) -> bool:
        """
        判斷是否可以將給定的牌組合成面子 (刻子或順子)。

        Args:
            tiles (list[Tile]): 目前手上的牌。

        Returns:
            bool: 如果能夠組成面子則回傳 True，否則回傳 False。
        """
        if not tiles:
            return True
        first = tiles[0]
        if tiles.count(first) >= 3:
            new_tiles = tiles.copy()
            for _ in range(3):
                new_tiles.remove(first)
            if cls.can_form_melds(new_tiles):
                return True
        if first.is_suited() and first.rank <= 7:
            needed1 = Tile(first.rank + 1, first.type)
            needed2 = Tile(first.rank + 2, first.type)
            if needed1 in tiles and needed2 in tiles:
                new_tiles = tiles.copy()
                new_tiles.remove(first)
                new_tiles.remove(needed1)
                new_tiles.remove(needed2)
                if cls.can_form_melds(new_tiles):
                    return True
        return False

    @classmethod
    def is_win_hand(cls, tiles: list[Tile]) -> bool:
        """
        判斷給定的牌是否為胡牌（和牌）。

        Args:
            tiles (list[Tile]): 目前手上的牌。

        Returns:
            bool: 如果是胡牌則回傳 True，否則回傳 False。
        """
        if (len(tiles) - 2) % 3 != 0:
            return False
        sorted_tiles = sorted(tiles)
        for i in range(len(sorted_tiles) - 1):
            if sorted_tiles[i] == sorted_tiles[i + 1]:
                remaining = sorted_tiles[:i] + sorted_tiles[i + 2:]
                if cls.can_form_melds(remaining):
                    return True
        return False

    @classmethod
    def ready_hand_options(cls, hand: list[Tile]) -> list[Tile]:
        """
        判斷當前手牌的聽牌。

        Args:
            hand (list[Tile]): 目前手上的牌。

        Returns:
            list[Tile]: 可以聽的牌列表。
        """
        waiting = set()

        for candidate in DECK_TILES:
            new_hand = hand + [candidate]
            if cls.is_win_hand(new_hand):
                waiting.add(candidate)
        return list(waiting)