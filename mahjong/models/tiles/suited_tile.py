from models.tiles.tile import Tile
from core.enums import TileType, ChiNumber
from errors import InvalidTileTypeError

class SuitedTile(Tile):
    def __init__(self, rank: int, type_: TileType):
        """
        初始化一張麻將牌。

        Args:
            rank (int): 牌的數值，1-9(萬、筒、條)。
            type_ (TileType): 牌的種類，萬筒條。
        """
        if type_ not in (t:=TileType.suited()):
            raise InvalidTileTypeError(type_, t)
        super().__init__(rank, type_)
        self._validate()

    def __str__(self):
        if (ret:=Tile.__repr__(self)) is not None: return ret
        num = ChiNumber.all_chinese()[self.rank - 1] if Tile._display_format == 2 else ChiNumber.all_fullwidth()[self.rank - 1]
        return f"{num}{self.type.value}"