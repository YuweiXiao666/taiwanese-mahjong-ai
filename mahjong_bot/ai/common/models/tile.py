from dataclasses import dataclass

from .suit import Suit


@dataclass(frozen=True)
class Tile:
    suit: Suit # 花色
    rank: int | None  # 數字 [1,9]

    def __str__(self):
        if self.suit == Suit.NONE_TILE:
            return "None Tile" 
        
        tile_name = f"{self.rank}{self.suit.name}"
        return tile_name
    
    @property
    def type(self):
        tile_type = (self.rank -1) + self.suit
        return tile_type
    
    @staticmethod
    def from_str(tile_name: str) -> "Tile":
        rank = int(tile_name[0]) if tile_name[0].isdigit() else None
        suit = Suit[tile_name[-1]]
        return Tile(suit, rank)
    
    def from_type(tile_type: int) -> "Tile":
        if tile_type > Suit.NONE_TILE:
            raise ValueError("Invalid tile_type = {tile_type}")
        if tile_type == Suit.NONE_TILE:
            suit = Suit.NONE_TILE
            return Tile(suit, None)
        if tile_type >= Suit.DRAGON:
            suit = Suit.DRAGON
            index = tile_type - suit
            return Tile(suit, index+1)
        if tile_type >= Suit.WIND:
            suit = Suit.WIND
            index = tile_type - suit
            return Tile(suit, index+1) 
        if tile_type >= Suit.SOUZU:
            suit = Suit.SOUZU
            index = tile_type - suit
            return Tile(suit, index+1)
        if tile_type >= Suit.PINZU:
            suit = Suit.PINZU
            index = tile_type - suit
            return Tile(suit, index+1)
        if tile_type >= Suit.MANZU:
            suit = Suit.MANZU
            index = tile_type - suit
            return Tile(suit, index+1)
        else:   
            raise ValueError(f"Invalid tile_type = {tile_type}")
        
    

