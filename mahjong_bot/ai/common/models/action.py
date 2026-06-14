from dataclasses import dataclass

from ai.common.keys import ActionType
# from ai.common.maps import ACTION_MAP

from .tile import Tile

INVALID_CHI_BASES = {7, 8, 16, 17, 25, 26, 27, 28 ,29, 30, 31, 32 ,33, 34}

@dataclass(frozen=True)
class Action:
    type: ActionType
    tiles: Tile | list[Tile] | None = None

    def __repr__(self):
        if isinstance(self.tiles, list):
            return f"Action(type={self.type.name}, variant={self.type.variant}, tiles={[str(t) for t in self.tiles]})"
        else:
            return f"Action(type={self.type.name}, variant={self.type.variant}, tiles={self.tiles})"
    
    @staticmethod
    def is_valid_chi(base: int) -> bool:
        """
        判斷順子起始牌是否可作「吃」。

        Args:
            base (int): 順子最低張 (in [0, 26])

        Returns:
            bool: True = 合法, False = 不合法
        """
        return base not in INVALID_CHI_BASES
    
    @classmethod
    def from_str(
            cls,
            action_name: str,
            tile_names: str | list[str] | None = None, 
            target_tile: str | None = None,
    ):
        type = ActionType[action_name]

        match type:
            case ActionType.PASS:
                return Action(type)
            case ActionType.HU | ActionType.SELF_DRAW | ActionType.ROB_KONG:
                return Action(type)
            case ActionType.DISCARD | ActionType.PONG | ActionType.KONG_EXPOSED | ActionType.KONG_CONCEALED | ActionType.KONG_ADD:
                tile = Tile.from_str(tile_names)
                return Action(type, tile)
            case ActionType.CHI:
                tiles = []
                for tile_name in tile_names:
                    tile = Tile.from_str(tile_name)
                    tiles.append(tile)
                if target_tile and target_tile in tile_names:
                    variant = tile_names.index(target_tile)
                    type = ActionType((type.index, variant))
                    return Action(type, tiles)
                else:
                    # 無 target 資訊: 來自其他家的鳴牌資訊
                    return Action(type, tiles)
            case ActionType.DRAW_TILE:
                if tile_names:
                    tile = Tile.from_str(tile_names)
                    return Action(type, tiles=tile)
                else:
                    return Action(type)
            case ActionType.CHUCK | ActionType.DRAW:
                return Action(type)
            
    def from_str_list(tile_names: list[str], variant: int = 0):
        length = len(tile_names)
        if length not in (3, 4):
            raise ValueError(f"Invalid list of tiles: {tile_names}")
        
        tiles = []
        for tile_name in tile_names:
            tile = Tile.from_str(tile_name)
            tiles.append(tile)

        if all(tile.type == tiles[0].type for tile in tiles):
            if length == 3:
                return Action(ActionType.PONG, tiles=tiles[0])
            if length == 4:
                match variant:
                    case 0:
                        return Action(ActionType.KONG_EXPOSED, tiles=tiles[0])
                    case 1:
                        return Action(ActionType.KONG_CONCEALED, tiles=tiles[0])
                    case 2:
                        pass
                    case _:
                        pass

        if all(tiles[i].rank + 1 == tiles[i+1].rank for i in range(2)):
            return Action(ActionType.CHI, tiles)
        
    @classmethod
    def from_id(cls, action_type: int, variant: int, tile_type:int):
        action_type = ActionType((action_type, variant))
        
        match action_type:
            case ActionType.DISCARD:
                tiles = Tile.from_type(tile_type)
                return Action(action_type, tiles)
            case ActionType.CHI | ActionType.CHI_LEFT | ActionType.CHI_MIDDLE | ActionType.CHI_RIGHT:
                if not Action.is_valid_chi(tile_type):
                    raise ValueError(f"Invalid CHI base: {tile_type}")
                action_type = ActionType.CHI
                tiles = [Tile.from_type(tile_type + i) for i in range(3)]
                return Action(action_type, tiles)
            case ActionType.PONG | ActionType.KONG_EXPOSED | ActionType.KONG_CONCEALED:
                return Action(action_type)
            case ActionType.PASS:
                return Action(action_type)
            case ActionType.HU | ActionType.SELF_DRAW | ActionType.ROB_KONG:
                return Action(action_type)
            case _:
                raise ValueError(f"Unknown ActionType: {action_type}")
            
    def api_format(self):
        match self.type:
            case ActionType.DISCARD:
                action_name = ActionType.DISCARD.name
                tile_names = str(self.tiles)
            case ActionType.CHI | ActionType.CHI_LEFT | ActionType.CHI_MIDDLE | ActionType.CHI_RIGHT:
                action_name = ActionType.CHI.name
                tile_names = [str(t) for t in self.tiles]
            case _:
                action_name = self.type.name
                tile_names = None
            
        return action_name, tile_names


