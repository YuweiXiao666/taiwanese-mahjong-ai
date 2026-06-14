from models.players import Player
from models.game.round import Round

class Game:
    def __init__(self, players: list[Player], room_id= None):
        self.room_id: int = room_id
        self.players: list[Player] = players
        self.round: Round = Round(self)
        self.history_round: list[Round] = []

    def __str__(self):
        s = f"Round: {self.round}\nPlayers:\n"
        s += f"\t{self.players[0]}\n"
        s += f"\t{self.players[1]}\n"
        s += f"\t{self.players[2]}\n"
        s += f"\t{self.players[3]}"
        return s

    def start(self) -> None:
        self.round.start()

    def play(self) -> None:
        self.round.play()

    def rotate_wind(self) -> None:
        for player in self.players:
            player.rotate_wind()

    def get_players_order(self, target_id: int) -> list[Player]:
        "取得非目標玩家的順序串列"
        player = next(p for p in self.players if p.id == target_id)
        idx = self.players.index(player)
        return [self.players[(idx + i) % 4] for i in range(1, 4)]

    # 便利方法（供查找玩家）
    def get_player_for_id(self, pid: int) -> Player:
        return next(p for p in self.players if p.id == pid)

    def get_player_idx(self, player: Player) -> int:
        return self.players.index(player)