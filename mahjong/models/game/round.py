from models.deck import Deck
from models.players import Player
from models.tiles import Tile
from core.enums import WinType
from models.finish import Victory, Finish
from rules import MeldChecker, WinChecker
from utils.tile_converter import tile_to_str, tiles_to_str, meld_to_str, melds_to_str

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from models.game.game import Game

class Round:
    def __init__(self, game: "Game"):
        self.game: "Game" = game
        self.wind: int = 0
        self.deck: Deck = Deck()
        self.discarded_tiles: list[Tile] = []
        self.discarded_tiles_player: list[Player] = []
        self.turn: int = 1
        self.current_player: Player = self.game.players[0]
        self.last_tile: Tile | None = None
        # 勝利資訊
        self.victory: Victory = None
        self.is_game_over: bool = False
        self.has_chow_pong = False
        self.is_after_kong = False
        # 遊戲階段狀態
        self.phase = "出牌"
        self.phase_actor_ids: list[int] = [self.current_player.id]
        self.allowed_actions: dict[int, list[str]] = {self.current_player.id: ["出"]}
        self.allowed_options: dict[int, dict[str, list[str]]] = {self.current_player.id: {"出": tiles_to_str(self.current_player.hand)}}
        # 鳴牌追蹤 (用於鳴牌階段)
        self.phase_claim_pids: dict[int, bool | str] = {}
        # 吃牌追蹤
        self.chow_tiles: list[Tile] = []


    def __str__(self):
        return str(self.deck)

    def add_discarded_tile(self, tile: Tile, player: Player) -> None:
        """加入打出的牌"""
        self.discarded_tiles.append(tile)
        self.discarded_tiles_player.append(player)

    def get_turn(self) -> int:
        return format(self.turn, "02d")

    def get_wind_type(self):
        from core.enums import WindType
        return list(WindType)[self.wind]
    def start(self) -> None:
        # 發牌
        cur_player: Player = self.current_player
        players_order: list[Player] = [cur_player] + self.game.get_players_order(cur_player.id)
        cur_player.hand = self.deck.draw_first_tile(17)
        for p in players_order[1:]:
            p.hand = self.deck.draw_first_tile(16)

        # 開局補花
        flower_flag = [0, 0, 0, 0]
        for i, p in enumerate(players_order):
            for tile in p.hand[:]:
                if tile.is_bonus():
                    p.bonus.append(tile)
                    p.remove_hand(tile)
                    draw_tile = self.deck.draw_last_tile()
                    flower_flag[i] += 1
                    p.hand.append(draw_tile)

        # 再補花
        while any(flower_flag):
            for i, p in enumerate(players_order):
                while flower_flag[i] > 0:
                    p_last_hand: Tile = p.hand[-flower_flag[i]]
                    flower_flag[i] -= 1
                    if p_last_hand.is_bonus():
                        p.bonus.append(p_last_hand)
                        p.remove_hand(p_last_hand)
                        draw_tile = self.deck.draw_last_tile()
                        flower_flag[i] += 1
                        p.hand.append(draw_tile)

        # 設定起手階段：莊家進入出牌階段
        self.set_phase_discard(self.current_player)

    def play(self) -> None:
        pass

    def next_player(self) -> Player:
        """輪到下一位玩家，並回傳之。"""
        idx = self.game.players.index(self.current_player)
        return self.game.players[(idx + 1) % 4]

    def end(self,
            winner: Player | None = None,
            win_type: WinType = WinType.SELF_DRAW,
            chuck_player: Player = None
            ) -> None:
        if winner:
            self.victory = self.get_player_victory(player=winner,
                                                   win_type=win_type,
                                                   chuck_player=chuck_player)
        else:
            self.victory = Finish(win_type=WinType.NO_WIN)
        self.is_game_over = True

    # ====== 階段管理與允許動作 ======
    def _build_discard_options(self, player: Player) -> list[str]:
        """產生『出』動作的選項列表（玩家可出的牌）。"""
        return tiles_to_str(player.hand, sort=True)

    def _build_kong_options(self, player: Player) -> list[str]:
        """產生『槓』動作的選項列表（暗槓+加槓），使用 MeldChecker 規則判定。"""
        try:
            # 使用 MeldChecker 檢查槓牌選項（不傳 tile 參數會檢查暗槓和加槓）
            kong_melds = MeldChecker.has_quadruplet(player.hand, melds=player.get_melds())
            # 提取可槓的牌種（去重）
            kong_options: set[str] = set()
            for meld in kong_melds:
                    # 取得槓子的牌種（第一張牌代表）
                    tiles = meld.get_tiles()
                    if tiles:
                        kong_options.add(tile_to_str(tiles[0]))
            return sorted(kong_options)
        except Exception as e:
            print(f"MeldChecker error: {e}, using fallback")

    def _build_claim_options(self, player: Player, seats: int = 0) -> dict[str, list[str]]:
        action_options = {}
        # 吃：下家
        if seats == 1:
            chow_options = MeldChecker.has_sequence(player.hand, self.last_tile)
            if chow_options:
                action_options["吃"] = melds_to_str(chow_options)
        # 碰：下家、對家、上家
        if seats in (1, 2, 3):
            pong_options = MeldChecker.has_triplet(player.hand, self.last_tile)
            if pong_options:
                action_options["碰"] = melds_to_str(pong_options)
        # 明槓：下家與對家
        if seats in (1, 2):
            kong_options = MeldChecker.has_quadruplet(player.hand, self.last_tile)
            if kong_options:
                action_options["槓"] = melds_to_str(kong_options)
        return action_options

    def set_phase_discard(self, player: Player, extra: bool = True) -> None:
        """切換到出牌階段：設定單一行動者與其可執行動作/選項。
        自動計算暗槓、加槓、自摸等動作。"""
        self.set_phase("出牌", player, [player])

        # 基本動作：出牌
        actions = ["出"]
        options = {"出": self._build_discard_options(player)}

        # 自動計算可執行的額外動作
        if extra:
            kong_options = self._build_kong_options(player)
            if kong_options:
                actions.append("槓")
                options["槓"] = kong_options

            can_win = WinChecker.is_win_hand(player.hand)
            if can_win:
                actions.append("胡")

        self.allowed_actions = {player.id: actions}
        self.allowed_options = {player.id: options}

    def set_phase_claim(self, player: Player, defaults: dict[str, list[str]] = {"過": []}) -> None:
        """切換到鳴牌階段：設定可行動者清單與其可執行動作（預設至少有『過』）。
        defaults 可用來為所有候選人預先填入相同行動選項（例如只給『過': []』），
        真正可吃/碰/槓/胡的玩家，應再由引擎更新 allowed_actions。"""
        oth_players: list[Player] = self.game.get_players_order(player.id)
        self.set_phase("鳴牌", actors=oth_players)

        for seat, player in enumerate(oth_players, 1):
            options = self._build_claim_options(player, seat)

            # 如果可以胡牌，加入胡牌action
            can_win = WinChecker.is_win_hand(player.hand + [self.last_tile])
            if can_win:
                self._update_player_actions(player.id, actions=["胡"])

            print(f"ZZZZZZZZZZ options({player.id}): {options}")
            self._update_player_actions(player.id, options=options)

        self.phase_actor_ids = list(self.allowed_actions.keys())
        self.phase_claim_pids = {p_id: False for p_id in self.phase_actor_ids}

        # 解除槓後摸牌Flag
        self.is_after_kong = False

    def can_player_act(self, player_id: int, action: str) -> bool:
        """檢查指定玩家是否可以執行該動作。"""
        return (player_id in self.phase_actor_ids and
                player_id in self.allowed_actions and
                action in self.allowed_actions[player_id])

    def _update_player_actions(self, player_id: int, actions: list[str] | None = None, options: dict[str, list[str]] = {}) -> None:
        """更新指定玩家的可執行動作與選項。"""
        if player_id not in self.allowed_actions:
            self.allowed_actions[player_id] = []
        if player_id not in self.allowed_options:
            self.allowed_options[player_id] = {}

        update_options = options.copy()

        only_actions = ["碰", "槓", "過"]
        if "槓" in options and self.phase == "出牌":
            only_actions.remove("槓")  # 出牌階段有多種選擇
        for k in only_actions:
            update_options.pop(k, None)
        update_actions = list(actions if actions else options.keys())
        if update_actions: update_actions.append("過")
        self.allowed_actions[player_id].extend(update_actions)
        self.allowed_options[player_id].update(update_options)

        if not self.allowed_actions[player_id]:
            self.allowed_actions.pop(player_id)
            self.allowed_options.pop(player_id)

    def get_player_options(self, player_id: int, action: str) -> list[str]:
        """取得指定玩家某動作的選項列表。"""
        if (player_id in self.allowed_options and
            action in self.allowed_options[player_id]):
            return self.allowed_options[player_id][action]
        return []

    def clear_phase(self) -> None:
        """清空階段資訊，回到未等待狀態。"""
        self.phase = None
        self.phase_actor_ids = []
        self.allowed_actions = {}
        self.allowed_options = {}
        self.phase_claim_pids = {}
        self.chow_tiles = []

    def set_phase(self, phase: str, cur_player: Player | None = None, actors: list[Player] | None = None) -> None:
        self.clear_phase()
        self.phase = phase
        if cur_player:
            banker = self.game.players[0]
            if self.current_player != cur_player and cur_player == banker:
                self.turn += 1
            self.current_player = cur_player
        if actors: self.phase_actor_ids = [p.id for p in actors]

    def register_claim(self, player_id: int, action: str) -> bool:
        """註冊玩家已鳴牌/pass，回傳是否所有玩家執行了"""
        # 僅在目前階段的行動者中標記
        if player_id not in self.phase_actor_ids:
            return False
        self.phase_claim_pids[player_id] = action
        # 檢查是否所有phase_actor_ids中的玩家都已執行
        return all(self.phase_claim_pids.get(pid, False) for pid in self.phase_actor_ids)

    def get_remaining_actors(self) -> list[int]:
        """取得尚未執行的玩家ID列表"""
        return [pid for pid in self.phase_actor_ids if not self.phase_claim_pids.get(pid, False)]

    def set_phase_draw(self, player: Player, extra: bool=True, is_after_kong: bool=False) -> Tile:
        """設定摸牌階段"""
        self.set_phase("摸牌", player)
        # 鐵七墩
        if self.deck.is_draw_game(14):
            self.end(win_type=WinType.NO_WIN)  # 流局
            return None

        # 摸牌
        draw_tile = self.deck.draw_first_tile()
        player.hand.append(draw_tile)

        # 是否為槓後摸牌
        self.is_after_kong = is_after_kong

        # 進入出牌階段
        self.set_phase_discard(player, extra)

        return draw_tile

    def set_phase_win(self, player: Player, tile: Tile = None) -> None:
        """設定胡牌階段"""
        if tile:
            self.end(winner=player, win_type=WinType.WIN_ON_DISCARD, chuck_player=self.current_player)
            self.set_phase("胡牌", player)

        else:
            self.set_phase("自摸", player)
            self.end(winner=player, win_type=WinType.SELF_DRAW)

    def get_player_victory(
            self,
            player: Player | None = None,
            win_type: WinType = WinType.SELF_DRAW,
            chuck_player: Player = None
            ) -> Victory:
        """取得指定玩家的勝利資訊（若無則回傳None）"""
        victory = Victory(round_=self,
                               winner=player,
                               win_type=win_type,
                               chuck_player=chuck_player,
                               winning_tile=self.last_tile if win_type is WinType.WIN_ON_DISCARD else None)
        return victory

    def get_player_tai(self, player: Player) -> int:
        """取得指定玩家的台數"""
        victory = self.get_player_victory(player=player,
                                          win_type=WinType.NO)
        return victory.tai_dict, victory.tai_count