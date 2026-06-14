from .base import Bot
from random import randint

class RandomTileBot(Bot):
    def __init__(self, room_id, player_id):
        super().__init__(room_id, player_id)

    def decide_action(self, message: dict) -> list[str, str]:
        t = message.get("type")
        data = message.get("data", {})
        executed_pid = data.get("玩家ID", None)
        executed_action = data.get("已執行動作", [])
        can_execute_action = data.get("可執行動作", [])
        actions = can_execute_action.get("可選動作", None)
        options = can_execute_action.get("選項", None)
        if actions:
            for action in actions:
                match action:
                    case "出":
                        dc = self.discard(options["出"])
                        print(f"[action, dc]: {[action, dc]}")
                        return [action, dc]
                    case "過":
                        return [action, None]
        return [None, None]

    def discard(self, hand_tiles: list) -> str:
        return hand_tiles[randint(0, len(hand_tiles) - 1)]