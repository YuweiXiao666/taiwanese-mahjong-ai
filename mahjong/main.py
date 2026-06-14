from models import Game, Player
from core.config import setup_config

from utils.game_info import *

setup_config()

players = [Player(x, x+1) for x in range(4)]
g = Game(players)
g.start()

print(visualize_public_info(g.round))
print(g.round)