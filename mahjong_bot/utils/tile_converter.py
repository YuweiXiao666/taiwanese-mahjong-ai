from __future__ import annotations
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from models.tiles import Tile
    from models.melds import Meld

def tile_to_str(tile: Tile) -> str:
    """單張牌轉字串

    Args:
        tile: 單張牌

    Returns:
        牌的字串表示
    """
    return str(tile)

def tiles_to_str(tiles: Tile | list[Tile] | None, sort = False) -> str | list[str] | None:
    """通用的 tile 轉字串函數

    Args:
        tiles: 單張牌、牌列表或 None

    Returns:
        對應的字串或字串列表，保持原有型別結構
    """
    if tiles is None:
        return None
    if isinstance(tiles, list):
        if sort:
            return [tile_to_str(tile) for tile in sorted(tiles)]
        else:
            return [tile_to_str(tile) for tile in tiles]
    else:
        return tile_to_str(tiles)

def meld_to_str(meld: Meld) -> list[str]:
    """鳴牌轉字串

    Args:
        meld: 鳴牌物件

    Returns:
        鳴牌的字串表示
    """
    return [str(tile) for tile in meld.tiles]

def melds_to_str(melds: list[Meld]) -> list[list[str]]:
    """多個鳴牌轉字串

    Args:
        melds: 鳴牌列表

    Returns:
        每個鳴牌的字串表示列表
    """
    return [meld_to_str(meld) for meld in melds]