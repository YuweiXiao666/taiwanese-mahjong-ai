from . import Tile, SuitedTile, HonorTile, BonusTile
from core.enums import TileType, WindType, DragonType, BonusType, ChiNumber

class TileFactory:
    @staticmethod
    def create(rank: int, type_: TileType) -> Tile:
        if type_ in TileType.suited():
            return SuitedTile(rank, type_)
        elif type_ in TileType.honors():
            return HonorTile(rank, type_)
        elif type_ in TileType.bonus():
            return BonusTile(rank, type_)
        else:
            raise ValueError(f"未知的牌型: {type_}")

    @staticmethod
    def create_from_string(s: str) -> Tile:
        """從字串建立牌物件"""
        s = s.strip()
        # 數牌 例如 1m, ９p
        if len(s) == 2:
            num, suit = s[0], s[1]
            rank = ChiNumber.to_rank(num)
            type_ = TileType(suit)
            return TileFactory.create(rank, type_)

        # 字牌（風牌）
        for i, wind in enumerate(WindType.all_types(), 1):
            if wind.value in s:
                return TileFactory.create(i, TileType.WINDS)

        # 字牌（元牌）
        for i, dragon in enumerate(DragonType.all_types(), 1):
            if dragon.value in s:
                return TileFactory.create(i, TileType.DRAGONS)

        # 花牌、季節牌
        for i, flower in enumerate(BonusType.all_flower_types(), 1):
            if flower.value in s:
                return TileFactory.create(i, TileType.FLOWERS)
        for i, season in enumerate(BonusType.all_season_types(), 1):
            if season.value in s:
                return TileFactory.create(i, TileType.SEASONS)

        raise ValueError(f"無法解析字串：{s}")