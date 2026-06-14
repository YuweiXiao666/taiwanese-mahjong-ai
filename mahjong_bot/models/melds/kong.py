from models.melds._same_tile import _SameTile
from core.enums import KongType

from typing import Literal

# 槓子（四張相同牌）
class Kong(_SameTile):
    size: Literal[4] = 4

    def __init__(self, tiles, kong_type: KongType = KongType.EXPOSED):
        self.kong_type = kong_type
        super().__init__(tiles)
        self._validate()

    def __str__(self):
        tile_strs = ", ".join(str(t) for t in self.tiles)
        match self.kong_type:
            case KongType.EXPOSED:
                return f"明槓: [{tile_strs}]"
            case KongType.CONCEALED:
                return f"暗槓: [{tile_strs}]"
            case KongType.ADDED:
                return f"加槓: [{tile_strs}]"

    def is_concealed(self) -> bool:
        """判斷是否為暗槓"""
        return self.kong_type == KongType.CONCEALED

    def is_added(self) -> bool:
        """判斷是否為加槓"""
        return self.kong_type == KongType.ADDED