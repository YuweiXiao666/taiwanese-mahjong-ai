from models.tiles.tile import Tile
from core.enums import TileType, BonusType
from errors import InvalidTileTypeError

class BonusTile(Tile):
    def __init__(self, rank: int, type_: TileType):
        """
        初始化一張麻將牌。

        Args:
            rank (int): 牌的數值，1-8(花)。
            type_ (TileType): 牌的種類，花牌。
        """
        if type_ not in (t:=TileType.bonus()):
            raise InvalidTileTypeError(type_, t)
        super().__init__(rank, type_)
        self._validate()

    def __str__(self):
        if (ret:=Tile.__repr__(self)) is not None: return ret
        match self.type:
            case TileType.FLOWERS:
                return f"{BonusType.all_flower_types()[self.rank - 1].value}花"
            case TileType.SEASONS | _:
                return f"{BonusType.all_season_types()[self.rank - 1].value}季"