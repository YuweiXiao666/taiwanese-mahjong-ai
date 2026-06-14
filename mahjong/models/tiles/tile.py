from core.enums import TileType
from errors import *
class Tile:
    """代表麻將的單張牌。"""
    # 顯示格式配置
    _display_format: int = 0

    @classmethod
    def set_display_format(cls, format_: int) -> None:
        if format_ not in range(3):
            raise ValueError("Invalid display format")
        cls._display_format = format_

    def __init__(self, rank: int, type_: TileType):
        """
        初始化一張麻將牌。

        Args:
            rank (int): 牌的數值，例如 1-9(萬、筒、條)、1-4(風)、1-3(元)、1-8(花)。
            type_ (TileType): 牌的種類，例如 'm'(萬)、'p'(筒)、's'(條)、'w'(風)、'd'(元)、'f'(花)。
        """
        self.rank = rank
        self.type = type_
        self._validate()

    def __repr__(self):
        if Tile._display_format == 0: return f"{self.rank}{self.type.value}"

    def __hash__(self):
        return hash((self.rank, self.type))

    def __eq__(self, other):
        return isinstance(other, Tile) and self.rank == other.rank and self.type == other.type

    def __lt__(self, other):
        """自訂排序規則：先按 TYPE_ORDER 排序 type，再按 rank 排序"""
        if not isinstance(other, Tile):
            return NotImplemented
        if self.type != other.type:
            return TileType.sort_order()[self.type] < TileType.sort_order()[other.type]
        return int(self.rank) < int(other.rank)

    def _validate(self) -> None:
        if self.type not in TileType.all_types():
            raise InvalidTileTypeError(self.type, TileType.all_types())

        match (self.type, self.rank):
            case TileType.CHARACTERS | TileType.DOTS | TileType.BAMBOOS, x if not (1 <= x <= (mx:=9)):
                raise InvalidTileRankError("數字", self, max_rank=mx)
            case TileType.WINDS, x if not (1 <= x <= (mx:=4)):
                raise InvalidTileRankError("風", self, max_rank=mx)
            case TileType.DRAGONS, x if not (1 <= x <= (mx:=3)):
                raise InvalidTileRankError("三元", self, max_rank=mx)
            case TileType.FLOWERS | TileType.SEASONS, x if not (1 <= x <= (mx:=4)):
                raise InvalidTileRankError("花/季", self, max_rank=mx)

    def is_bonus(self) -> bool:
        """判斷該牌是否為花牌。"""
        return self.type in [TileType.FLOWERS, TileType.SEASONS]

    def is_suited(self) -> bool:
        """判斷該牌是否為數牌（萬、餅、索）。"""
        return self.type in TileType.suited()

    def is_honors(self) -> bool:
        """判斷該牌是否為數牌（萬、餅、索）。"""
        return self.type in TileType.honors()

    def is_dragons(self) -> bool:
        return self.type is TileType.DRAGONS

    def is_winds(self) -> bool:
        return self.type is TileType.WINDS