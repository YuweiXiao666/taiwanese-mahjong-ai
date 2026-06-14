from . import Meld, Chow, Pong, Kong, Pair
from models.tiles import Tile
from core.enums import KongType

class MeldFactory:
    @staticmethod
    def create(tiles: list[Tile], kong_type: KongType = KongType.EXPOSED) -> Meld:
        match len(tiles):
            case 2:
                return Pair(tiles)
            case 3:
                if all(t == tiles[0] for t in tiles):
                    return Pong(tiles)
                return Chow(tiles)
            case 4:
                return Kong(tiles, kong_type)
            case _:
                raise ValueError(f"不支援的牌數量：{len(tiles)}")