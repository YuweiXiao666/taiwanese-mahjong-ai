# src/games/engine.py
from typing import Dict, Any, List
from fastapi import HTTPException
from models import Game, Round, Player, TileFactory, Tile, MeldFactory
from core.enums import KongType, WinType, MeldType
from utils.tile_converter import tile_to_str, tiles_to_str
import json

ACTION_PRIORITY = {
        "胡": 4,
        "槓": 3,
        "碰": 2,
        "吃": 1,
        "過": 0
    }

class ActionEngine:
    def __init__(self, game: Game):
        self.game = game
        self.round: Round = game.round

    def _get_player(self, pid: int) -> Player:
        try:
            return next(p for p in self.game.players if p.id == pid)
        except StopIteration:
            raise HTTPException(status_code=404, detail=f"玩家 {pid} 不存在")

    # === 對外統一入口 ===
    def handle_action(self, room_id: int, req: Dict[str, Any]) -> Dict[str, Any]:
        pid = req["玩家ID"]
        action = req["動作"]
        player = self._get_player(pid)

        match action:
            case "出":
                return self._handle_discard(player, req["牌"])
            case "槓":
                # 確認階段
                if self.round.phase == "鳴牌":
                    return self._handle_exposed_kong(player)
                elif self.round.phase == "出牌":
                    return self._handle_kong(player, req["牌"])
            case "碰":
                return self._handle_pong(player)
            case "過":
                return self._handle_pass(player)
            case "吃":
                return self._handle_chow(player, req["牌"])
            case "胡":
                if self.round.phase == "鳴牌":
                    return self._handle_win(player)
                elif self.round.phase == "出牌":
                    return self._handle_self_draw(player)
            case "鳴":
                return self._handle_meld(player, req["牌"])
            case _:
                raise HTTPException(status_code=400, detail=f"未知動作: {action}")

    # === 動作實作（MVP） ===
    def _handle_discard(self, player: Player, tile_str: str) -> Dict[str, Any]:
        # 檢查是否為該玩家的出牌階段
        if not self.round.can_player_act(player.id, "出"):
            raise HTTPException(status_code=400, detail="目前不在你的出牌階段")
        # 合法性檢查
        if tile_str not in self.round.allowed_options.get(player.id, {}).get("出", []):
            raise HTTPException(status_code=400, detail=f"玩家手上沒有 {tile_str}")
        # ||出牌||
        tile = TileFactory.create_from_string(tile_str)
        player.remove_hand(tile)
        self.round.add_discarded_tile(tile, player)
        self.round.last_tile = tile

        # 進入鳴牌階段
        self.round.set_phase_claim(player)

        return {
            "玩家ID": player.id,
            "動作": "出牌",
            "牌": str(tile)
        }

    def _handle_kong(self, player: Player, tile_str: str | None) -> Dict[str, Any]:
        # 初始宣告
        hand_count = -1
        # 檢查是否為該玩家的可槓牌階段
        if not self.round.can_player_act(player.id, "槓"):
            raise HTTPException(status_code=400, detail="目前不在你的可槓牌階段")
        # 合法性檢查
        if not tile_str and "槓" in self.round.allowed_actions.get(player.id, {}):
            # 無指定牌，表示是明槓
            raise HTTPException(status_code=400, detail="此階段無法明槓")
        elif tile_str and (kongs:=self.round.allowed_options.get(player.id, {}).get("槓", None)):
            # 檢查指定牌是否在可槓牌列表中
            if tile_str not in kongs:
                raise HTTPException(status_code=400, detail=f"傳入的牌無法槓牌: {tile_str}")
            # 有指定牌，表示是暗/加槓
            tile = TileFactory.create_from_string(tile_str)
            hand_count = player.hand.count(tile)
            match hand_count:
                case 1:
                    # ||加槓||
                    pong = player.find_pong(tile)
                    player.melds.remove(pong)
                    player.melds.append(pong.to_kong())
                    player.hand.remove(tile)
                case 4:
                    # ||暗槓||
                    player.melds_2.append(MeldFactory.create([tile]*4, KongType.CONCEALED))
                    for _ in range(4):
                        player.hand.remove(tile)
        else:
            raise HTTPException(status_code=400, detail="玩家手上沒有可槓的牌")

        # 進入摸牌階段
        draw_tile = self.round.set_phase_draw(player, is_after_kong=True)

        return {
            "玩家ID": player.id,
            "動作": "槓牌",
            "牌": tile_str,
            "暗槓": hand_count == 4,
            "摸牌": tile_to_str(draw_tile) if draw_tile else None
        }

    def _handle_exposed_kong(self, player: Player) -> Dict[str, Any]:
        # 檢查是否為該玩家的可槓牌階段
        if not self.round.can_player_act(player.id, "槓"):
            raise HTTPException(status_code=400, detail="目前不在你的可槓牌階段")

        # 檢查所有可執行玩家是否給予動作
        final_result_player_id, final_result_action, ans_draw_tile, ans_chow_tiles = self._handle_meld(player, "槓")

        res = {
            "玩家ID": player.id,
            "動作": "明槓",
            "牌": tile_to_str(self.round.last_tile),
            "鳴牌結果": {
                "玩家ID": final_result_player_id,
                "動作": final_result_action,
                "吃牌": tiles_to_str(ans_chow_tiles) if ans_chow_tiles else None
            },
            "摸牌": tile_to_str(ans_draw_tile) if ans_draw_tile else None
        }
        return res

    def _handle_meld(self, player: Player, action: str) -> tuple:
        # 確認階段
        if self.round.phase != "鳴牌":
            raise HTTPException(status_code=400, detail="目前不在鳴牌階段")
        # 如果沒有其他玩家可執行動作，則直接通過
        if not self.round.phase_actor_ids:
            return (None, None, None, None)
        if self.round.phase_claim_pids.get(player.id, True):
            raise HTTPException(status_code=400, detail="你已經執行過鳴牌動作")
        # 把玩家加入已鳴牌行列
        if self.round.register_claim(player.id, action):
            # 如果全部玩家都已經回應，並取得優先最高者
            ans_player_id, ans_action = sorted(self.round.phase_claim_pids.items(),
                                        key=lambda kv: -ACTION_PRIORITY[kv[1]])[0]
            print(f"XXXXXXXXXXXXXX sorted: {sorted(self.round.phase_claim_pids.items(), key=lambda kv: -ACTION_PRIORITY[kv[1]])}")
            print(f"XXXXXXXXXXXXXX ans_player_id: {ans_player_id} | ans_action: {ans_action}")
            draw_tile = None
            chow_tiles = []
            ans_player = self.game.get_player_for_id(ans_player_id)
            # ||鳴牌||
            match ans_action:
                case "吃":
                    print("ZZZZZZZZZZZZZZZZZZZZ 鳴牌 (吃)")
                    chow_tiles = self.round.chow_tiles
                    tile = self.round.last_tile
                    ans_player.melds.append(MeldFactory.create(chow_tiles))
                    for t in chow_tiles:
                        if t != tile:
                            ans_player.hand.remove(t)

                    self.round.has_chow_pong = True
                    # 進入出牌階段
                    self.round.set_phase_discard(ans_player, False)

                case "碰":
                    # ||碰牌||
                    print("ZZZZZZZZZZZZZZZZZZZZ 鳴牌 (碰)")
                    tile = self.round.last_tile
                    ans_player.melds.append(MeldFactory.create([tile]*3))
                    for _ in range(2):
                        ans_player.hand.remove(tile)

                    self.round.has_chow_pong = True
                    # 進入出牌階段
                    self.round.set_phase_discard(ans_player, False)

                case "過":
                    # ||過牌||
                    print("ZZZZZZZZZZZZZZZZZZZZ 鳴牌 (過)")

                    # 進入摸牌階段
                    ans_player_id, ans_action = None, None
                    next_player = self.round.next_player()
                    draw_tile = self.round.set_phase_draw(next_player)

                case "槓":
                    # ||明槓||
                    print("ZZZZZZZZZZZZZZZZZZZZ 鳴牌 (明槓)")
                    tile = self.round.last_tile
                    ans_player.melds.append(MeldFactory.create([tile]*4))
                    for _ in range(3):
                        ans_player.hand.remove(tile)

                    self.round.has_chow_pong = True
                    # 進入摸牌階段
                    draw_tile = self.round.set_phase_draw(ans_player, extra=False, is_after_kong=True)

            return (ans_player_id, f"{ans_action}牌" if ans_action else None, draw_tile, chow_tiles)
        return (None, None, None, None)

    def _handle_pong(self, player: Player) -> Dict[str, Any]:
        # 檢查是否為該玩家的可碰牌階段
        if not self.round.can_player_act(player.id, "碰"):
            raise HTTPException(status_code=400, detail="目前不在你的可碰牌階段")

        # 檢查所有可執行玩家是否給予動作
        final_result_player_id, final_result_action, ans_draw_tile, ans_chow_tiles = self._handle_meld(player, "碰")

        res = {
            "玩家ID": player.id,
            "動作": "碰牌",
            "牌": tile_to_str(self.round.last_tile),
            "鳴牌結果": {
                "玩家ID": final_result_player_id,
                "動作": final_result_action,
                "吃牌": tiles_to_str(ans_chow_tiles) if ans_chow_tiles else None
            },
            "摸牌": tile_to_str(ans_draw_tile) if ans_draw_tile else None
        }
        return res

    def _handle_pass(self, player: Player) -> Dict[str, Any]:
        # 檢查是否為該玩家的可過牌階段
        if not self.round.can_player_act(player.id, "過"):
            raise HTTPException(status_code=400, detail="目前不在你的可過牌階段")

        # 檢查所有可執行玩家是否給予動作
        final_result_player_id, final_result_action, ans_draw_tile, ans_chow_tiles = self._handle_meld(player, "過")

        res = {
            "玩家ID": player.id,
            "動作": "過牌",
            "牌": tile_to_str(self.round.last_tile),
            "鳴牌結果": {
                "玩家ID": final_result_player_id,
                "動作": final_result_action,
                "吃牌": tiles_to_str(ans_chow_tiles) if ans_chow_tiles else None
            },
            "摸牌": tile_to_str(ans_draw_tile) if ans_draw_tile else None
        }
        return res

    def _handle_chow(self, player: Player, tiles_str: list[str] | None) -> Dict[str, Any]:
        # 檢查是否為該玩家的可吃牌階段
        if not self.round.can_player_act(player.id, "吃"):
            raise HTTPException(status_code=400, detail="目前不在你的可吃牌階段")

        # 檢查tiles_str
        if not tiles_str:
            raise HTTPException(status_code=400, detail="未傳入要吃的牌組")

        if isinstance(tiles_str, str):
            try:
                tiles_str = json.loads(tiles_str)
            except Exception:
                pass  # 保持原樣

        self.round.chow_tiles = [TileFactory.create_from_string(t) for t in tiles_str]

        # 檢查所有可執行玩家是否給予動作
        final_result_player_id, final_result_action, ans_draw_tile, ans_chow_tiles = self._handle_meld(player, "吃")

        res = {
            "玩家ID": player.id,
            "動作": "吃牌",
            "牌": tile_to_str(self.round.last_tile),
            "鳴牌結果": {
                "玩家ID": final_result_player_id,
                "動作": final_result_action,
                "吃牌": tiles_to_str(ans_chow_tiles) if ans_chow_tiles else None
            },
            "摸牌": tile_to_str(ans_draw_tile) if ans_draw_tile else None
        }
        return res

    def _handle_self_draw(self, player: Player) -> Dict[str, Any]:
        # 檢查是否為該玩家的可胡牌階段
        if not self.round.can_player_act(player.id, "胡"):
            raise HTTPException(status_code=400, detail="目前不在你的可自摸階段")

        self.round.set_phase_win(player)
        return {
            "玩家ID": player.id,
            "動作": "自摸",
            "牌": tile_to_str(player.hand[-1]),
        }

    def _handle_win(self, player: Player) -> Dict[str, Any]:
        # 檢查是否可以胡牌
        if not self.round.can_player_act(player.id, "胡"):
            raise HTTPException(status_code=400, detail="目前不能胡牌")

        tile = self.round.last_tile
        self.round.set_phase_win(player, tile)
        return {
            "玩家ID": player.id,
            "動作": "胡牌",
            "牌": tile_to_str(tile),
        }