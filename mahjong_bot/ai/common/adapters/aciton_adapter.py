import numpy as np

from ai.common.keys import ActionType, JsonKey
from ai.common.models import Action, Tile


class ActionAdapter:
    def __init__(
            self
    ):
        self.executed_actions = []
        self.available_actions = []
        self.target_tile = None
        pass

    def to_dict(self):
        data = {
            JsonKey.EXECUTED_ACTION.value: self.executed_actions,
            JsonKey.AVAILABLE_ACTIONS.value: self.available_actions
        }
        return data

    def set_target_tile(self) -> None:
        action = self.executed_actions[0] if self.executed_actions else None
        self.target_tile = str(action.tiles) if action and isinstance(action.tiles, Tile) else None
    
    def get_target_tile(self) -> Tile | None:
        target_tile = self.target_tile
        self.target_tile = None
        return target_tile
    
    def adapt_executed_actions(self, executed_actions: list | None = None):
        action_list = [] # action_list (list[Action]): 處理 "已執行動作" (自動遺忘上次的已執行動作)
        for action_dict in executed_actions or []:
            action_name = action_dict.get(JsonKey.ACTION) # action_name (str): {"出", "吃", "碰"...}
            tile_names  = action_dict.get(JsonKey.TILE)   # tile_names: (str | list): {"1萬", "2萬"...} or "["1萬", "2萬", "3萬"]" or None (模牌)
            action = Action.from_str(action_name, tile_names)
            action_list.append(action)
        self.executed_actions = action_list
        self.set_target_tile()

        return self.executed_actions

    def handle_options(self, action_list, target, options: list):
        for option in options:
            match ActionType[option]:
                case ActionType.PONG | ActionType.KONG_EXPOSED: 
                    if target:
                        action = Action.from_str(action_name=option,tile_names=target)
                        action_list.append(action)
                case ActionType.HU | ActionType.SELF_DRAW | ActionType.ROB_KONG | ActionType.PASS:
                    action = Action.from_str(action_name=option)
                    action_list.append(action)
                case _:
                    pass
        return
    
    def handle_choices(self, action_list, target, choices: dict):
        for action_name, choice in choices.items():
            for tile_names in choice:
                match ActionType[action_name] :
                    case ActionType.DISCARD:
                        action = Action.from_str(action_name,tile_names)
                        action_list.append(action)

                    case ActionType.CHI:
                        action = Action.from_str(action_name,tile_names,target_tile=target)
                        action_list.append(action)
                    
                    case ActionType.KONG_EXPOSED | ActionType.KONG_CONCEALED | ActionType.KONG_ADD:
                        action = Action.from_str(action_name,tile_names)
                        action_list.append(action)
        return
     
    def adapt_available_actions(self, available_actions: dict | None = None):     
        target = self.get_target_tile() # target (str): 最後打出的一張牌
        action_list = []                # action_list (list[Action]): 處理 "可執行動作" (自動遺忘上次的可執行動作)

        # options (list): 處理 "可選動作"
        options = available_actions.get(JsonKey.ACTION_OPTIONS) or []
        self.handle_options(action_list, target, options)

        # choices (dict): 處理 "選項"
        choices = available_actions.get(JsonKey.CHOICES) or {}
        self.handle_choices(action_list, target, choices)

        self.available_actions = action_list
        return self.available_actions
    
    @property
    def action_mask(self):
        action_mask = np.zeros(shape=(6, 3, 35), dtype=np.int8)

        for action in self.available_actions or []:
            index = action.type.index
            variant = action.type.variant

            if isinstance(action.tiles, Tile):
                 base_tile = action.tiles.type
            elif isinstance(action.tiles, list):   
                 base_tile = action.tiles[0].type
            else:
                 base_tile = 34

            action_mask[index, variant, base_tile] = 1
            
        return action_mask
    
    def summarize_action_mask(mask):
        actions = np.argwhere(mask == 1)
        for t, v, tile in actions or []:
            print(f" - type={t}, variant={v}, tile={tile}")
        
    


