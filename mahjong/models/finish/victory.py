from models.players import Player
from models.tiles import Tile
from models.melds import Meld
from core.enums import WinType, WindType
from models.finish.finish import Finish
from models.finish.scoring import Scoring

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from models.game.round import Round

class Victory(Finish):
    def __init__(self, round_: "Round",
                 winner: Player,
                 win_type: WinType,
                 chuck_player: Player = None,
                 winning_tile: Tile = None
                 ):
        """
        勝利資訊
        :param winner: 胡牌的玩家
        :param victory_type: 胡牌類型（0=無，1=自摸，2=胡牌）
        :param gun_player: 放銃玩家（若為自摸則為None）
        :param winning_tile: 胡牌的牌（自摸為摸的牌，放銃為打出的牌）
        """
        self.round: "Round" = round_
        self.winner: Player = winner
        self.win_type: WinType = win_type
        self.chuck_player: Player = chuck_player  # 放銃玩家（如果有）
        self.tiles: list[Tile] = winner.hand
        self.melds: list[Meld] = winner.get_melds()
        self.winning_tile: Tile = winning_tile if winning_tile else self.tiles[-1]  # 胡牌的牌（自摸或放銃牌）
        self.score: Scoring = Scoring(hand=winner.hand,
                                melds=winner.get_melds(),
                                turn=self.round.turn,
                                round_wind=self.round.wind,
                                player_wind=winner.wind,
                                is_dealer=winner.get_wind_type() is WindType.EAST, # winner.wind==0
                                is_self_draw=win_type is WinType.SELF_DRAW,
                                is_last_tile=False,     # TODO
                                has_chow_pong=round_.has_chow_pong,
                                is_bloom_after_kong=self.round.is_after_kong
                                )
        self.tai_dict: dict[str, int] = self.score.calculate()
        self.tai_count: int = sum(self.tai_dict.values())

    def __str__(self):
        # 基本的勝利信息
        result = f"勝利玩家：{self.round.stringify_player(self.winner)}\n"
        result += f"胡牌類型：{self.win_type.value}\n"

        self_draw = True
        if self.win_type is WinType.WIN_ON_DISCARD:
            self_draw = False

        # 加入放銃玩家（如果有）
        if not self_draw and self.chuck_player:
            result += f"放銃玩家：{self.round.stringify_player(self.chuck_player)}\n"

        # 加入胡牌的牌（自摸或放銃牌）
        if self.winning_tile:
            result += f"{"自摸" if self_draw else "放銃"}的牌：{self.winning_tile}"

        sorted_tiles = sorted(self.tiles)
        # 顯示手牌與副露
        result += f"\n玩家手牌：{' '.join(map(str, sorted_tiles))} {self.winning_tile if not self_draw else ""}"
        result += f"\n玩家副露：{' | '.join(map(str, self.melds))}"

        return result