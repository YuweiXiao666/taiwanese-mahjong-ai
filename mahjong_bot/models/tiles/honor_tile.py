from models.tiles.tile import Tile
from core.enums import TileType, WindType, DragonType
from errors import InvalidTileTypeError

class HonorTile(Tile):
    def __init__(self, rank: int, type_: TileType):
        """
        初始化一張麻將牌。

        Args:
            rank (int): 牌的數值，1-4(風)、1-3(元)。
            type_ (TileType): 牌的種類，字牌: 風牌、三元牌。
        """
        if type_ not in (t:=[TileType.WINDS, TileType.DRAGONS]):
            raise InvalidTileTypeError(type_, t)
        super().__init__(rank, type_)
        self._validate()

    def __str__(self):
        if (ret:=Tile.__repr__(self)) is not None: return ret
        match self.type:
            case TileType.WINDS:
                return f"{WindType.all_types()[self.rank - 1].value}風"
            case TileType.DRAGONS | _:
                return f"{DragonType.all_types()[self.rank - 1].value}"