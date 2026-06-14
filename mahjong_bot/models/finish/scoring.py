from collections import Counter
from models.tiles import Tile, TileFactory, BonusTile
from models.melds import Meld
from rules import *

TC = TileFactory.create
ALL_SCORES = {
    "莊家": 1,
    "門清": 1,
    "自摸": 1,
    "不求人": 1,
    "半求人": 1,
    "海底撈月": 1,
    "全求人": 2,
    "平胡": 2,
    "河底撈魚": 1,
    "搶槓": 1,
    "槓上開花": 1,
    "獨聽": 1,
    # "八仙過海": 1,
    # "七搶一": 8,
    # "正花": 1,
    # "花槓": 1,
    "五暗刻": 8,
    "四暗刻": 5,
    "三暗刻": 2,
    "清一色": 8,
    "混一色": 4,
    "字一色": 8,
    "碰碰胡": 4,
    "大三元": 8,
    "小三元": 4,
    "三元牌": 1,
    "大四喜": 16,
    "小四喜": 8,
    "風圈牌": 1,
    "風位牌": 1,
    "天胡": 16,
    "地胡": 16,
    "人胡": 16,
}

EXCLUSIVE_RULES = {
    "五暗刻": ["四暗刻", "三暗刻"],
    "四暗刻": ["三暗刻"],
    "大三元": ["小三元", "三元牌"],
    "小三元": ["三元牌"],
    "大四喜": ["小四喜", "風圈牌", "風位牌"],
    "小四喜": ["風圈牌", "風位牌"],
    "清一色": ["混一色", "字一色"],
    "混一色": ["清一色", "字一色"],
    "字一色": ["清一色", "混一色"],
    "天胡": ["自摸", "門清", "不求人"], # 天聽、地聽
    "地胡": ["自摸", "門清", "不求人"], # 天聽、地聽
    "人胡": ["門清"], # 天聽、地聽
}

class Scoring():
    """台灣 16 張麻將計分類別。

    此類別負責整理玩家的手牌、進牌、副露、以及各種特殊情境，
    並提供是否可胡牌的初步判斷。後續可搭配台數計算函式使用。

    Attributes:
        hand16 (list[Tile]): 固定 16 張的基礎手牌（若本局處於摸牌後未打出狀態，
            會把最後進來的第 17 張拆開存放到 `last_tile_of_hand`）。
        melds (list[Meld]): 副露牌組（吃、碰、槓；每組視為 3 張基數）。
        round_wind (int): 場風（東=1, 南=2, 西=3, 北=4）。
        player_wind (int): 自風（東=1, 南=2, 西=3, 北=4）。
        is_dealer (bool): 是否為莊家。
        is_self_draw (bool): 是否自摸胡。
        is_last_tile (bool): 是否海底牌（最後一張牌）。
        is_bloom_after_kong (bool): 是否槓上開花。預設 False。
        is_rob_kong (bool): 是否搶槓胡。預設 False。
        last_tile_of_hand (Tile | None): 最後摸進來的那張牌（第 17 張）。
            若目前不在摸牌後狀態則為 None。
        can_win (bool): 是否可胡；以 `hand16 + [last_tile_of_hand]` 進行合法胡牌檢查。
    """
    def __init__(self,
                 hand: list[Tile],
                 melds: list[Meld],
                #  bonus: list[BonusTile],
                 turn: int,
                 round_wind: int,
                 player_wind: int,
                 is_dealer: bool,
                 is_self_draw: bool,
                 is_last_tile: bool,
                 has_chow_pong: bool = True,
                 is_bloom_after_kong: bool = False,
                 is_rob_kong: bool = False):
        # 玩家手牌（最多 17 張，若包含最後進牌則會額外處理）
        self.hand16: list[Tile] = hand
        # 副露牌組
        self.melds: list[Meld] = melds
        # self.bonus: list[BonusTile] = bonus  # 花牌，本規則不採用

        self.turn: int = turn
        self.round_wind: int = round_wind
        self.player_wind: int = player_wind
        self.is_dealer: bool = is_dealer
        self.is_self_draw: bool = is_self_draw
        self.is_last_tile: bool = is_last_tile
        self.has_chow_pong: bool = has_chow_pong
        self.is_bloom_after_kong: bool = is_bloom_after_kong
        self.is_rob_kong: bool = is_rob_kong

        # 判斷最後進牌（如果手牌數 + 副露*3 == 17，表示有第 17 張）
        if len(hand) + len(self.melds) * 3 == 17:
            self.last_tile_of_hand: Tile = hand[-1]
            self.hand16 = hand[:-1]
        else:
            self.last_tile_of_hand: Tile = None

        # 是否可胡牌
        self.can_win: bool = WinChecker.is_win_hand(hand + [self.last_tile_of_hand]) if self.last_tile_of_hand else False

    def calculate(self) -> dict[str, int]:
        score_table = {}
        for tai_name, score in ALL_SCORES.items():
            if callable(method:=getattr(self, f"is_{tai_name}", None)):
                if method():
                    score_table[tai_name] = score
        excluded = set()
        for tai_name, to_exclude in EXCLUSIVE_RULES.items():
            if tai_name in score_table:
                excluded.update(to_exclude)
        score_table = {k: v for k, v in score_table.items() if k not in excluded}
        return score_table

    def ready_hand_calculate(self) -> int:
        ready_hand_tiles = WinChecker.ready_hand_options(self.hand16)
        score = []
        for tile in ready_hand_tiles:
            self.hand16.append(tile)
            score.append(self.calculate())
            self.hand16.pop()
        return score

    def is_莊家(self) -> bool:
        return self.is_dealer

    def is_自摸(self) -> bool:
        return self.is_self_draw

    def is_門清(self) -> bool:
    # def is_門清(hand: list[Tile], melds: list[Meld]) -> bool:
        for meld in self.melds:
            if not (meld.is_kong() and meld.is_concealed()):
                return False
        return True

    def _is_海底牌(self) -> bool:
        return self.is_last_tile

    def _is_河底牌(self) -> bool:
        return self._is_海底牌()

    def is_海底撈月(self) -> bool:
        return self.is_自摸() and self._is_海底牌()

    def is_河底撈魚(self) -> bool:
        return not self.is_自摸() and self._is_河底牌()

    def is_槓上開花(self) -> bool:
        return self.is_bloom_after_kong

    def is_搶槓(self) -> bool:
        return self.is_rob_kong

    def _is_單騎(self) -> bool:
        """是否為單騎：只聽一張牌，且這張牌與其他組成對子"""
        ready_hands = WinChecker.ready_hand_options(self.hand16)
        if len(ready_hands) != 1: return False
        rh_tile = ready_hands[0]
        new_hand = self.hand16 + [rh_tile]
        sorted_tiles = sorted(new_hand)
        for i in range(len(sorted_tiles) - 1):
            if sorted_tiles[i] == sorted_tiles[i + 1]:
                pair_tile = sorted_tiles[i]
                remaining = sorted_tiles[:i] + sorted_tiles[i + 2:]
                if WinChecker.can_form_melds(remaining):
                    return pair_tile == rh_tile
        return False

    def _is_邊張(self) -> bool:
        """是否為邊張：聽 3 或 7 組成順子 1-2-3 或 7-8-9"""
        ready_hands = WinChecker.ready_hand_options(self.hand16)
        if len(ready_hands) != 1: return False
        rh_tile = ready_hands[0]
        if not rh_tile.is_suited(): return False
        if rh_tile.rank == 3:
            need_tiles = [TC(1, rh_tile.type), TC(2, rh_tile.type)]
        elif rh_tile.rank == 7:
            need_tiles = [TC(8, rh_tile.type), TC(9, rh_tile.type)]
        else:
            return False
        new_hand = self.hand16[:]
        for t in need_tiles:
            if t in new_hand:
                new_hand.remove(t)
            else:
                return False
        if WinChecker.is_win_hand(new_hand):
            return True
        return False

    def _is_崁張(self) -> bool:
        """是否為嵌張：順子中間張，例如聽5組成 4-5-6"""
        ready_hands = WinChecker.ready_hand_options(self.hand16)
        if len(ready_hands) != 1: return False
        rh_tile = ready_hands[0]
        if not rh_tile.is_suited(): return False
        if rh_tile.rank <= 1 or rh_tile.rank >= 9: return False
        need_tiles = [TC(rh_tile.rank - 1, rh_tile.type), TC(rh_tile.rank + 1, rh_tile.type)]
        new_hand = self.hand16[:]
        for t in need_tiles:
            if t in new_hand:
                new_hand.remove(t)
            else:
                return False
            if WinChecker.is_win_hand(new_hand):
                return True
        return False

    def is_獨聽(self) -> bool:
        return len(WinChecker.ready_hand_options(self.hand16)) == 1

    def _is_雙碰聽(self) -> bool:
        ready_hands = WinChecker.ready_hand_options(self.hand16)
        if len(ready_hands) != 2: return False
        return all(self.hand16.count(tile) == 2 for tile in ready_hands)

    def _is_兩面聽(self) -> bool:
        ready_hands = WinChecker.ready_hand_options(self.hand16)
        if len(ready_hands) != 2: return False
        if any(not tile.is_suited() for tile in ready_hands): return False
        ready_hands.sort()
        rh_tile = ready_hands[0]
        need_tile = TC(rh_tile.rank + 3, rh_tile.type)
        return need_tile == ready_hands[1] and not all(self.hand16.count(tile) == 2 for tile in ready_hands)

    def is_碰碰胡(self) -> bool:
        """
        檢查牌是否能全部拆成刻子 + 一對將（碰碰胡）。
        """
        if any(meld.is_chow() for meld in self.melds):
            return False
        hand176 = self.hand16 + ([self.last_tile_of_hand] if self.last_tile_of_hand else [])
        counter = Counter(hand176)
        values = list(counter.values())

        hand_len = len(hand176) + len(self.melds) * 3
        # 如果是16張判斷，單騎、雙碰聽必定為碰碰胡；兩面聽則不一定
        if hand_len == 16:
            # return values.count(2) == 0
            return self._is_單騎()
        # 只能有一組將，其餘都是刻子
        if values.count(2) != 1:
            return False
        if any(v not in (2, 3) for v in values):
            return False
        return True

    def _is_全副露(self) -> bool:
        hand176 = self.hand16 + ([self.last_tile_of_hand] if self.last_tile_of_hand else [])
        if len(hand176) <= 2 and len(self.melds) == 5:
            if any(meld.is_kong() and meld.is_concealed() for meld in self.melds):
                return False
            return True
        return False

    def is_全求人(self) -> bool:
        return not self.is_自摸() and self._is_全副露() and self.is_獨聽()

    def is_半求人(self) -> bool:
        return self.is_自摸() and self._is_全副露() and self.is_獨聽()

    def is_不求人(self) -> bool:
        return self.is_自摸() and self.is_門清()

    # def _is_有花牌(self) -> bool:
    #     return len(self.bonus) > 0

    def _is_有字牌(self) -> bool:
        hand176 = self.hand16 + ([self.last_tile_of_hand] if self.last_tile_of_hand else [])
        return any(not tile.is_suited() for tile in hand176) or \
               any(not meld.is_chow() and not meld.get_tiles()[0].is_suited() for meld in self.melds)

    def is_平胡(self) -> bool:
        # 檢查「非自摸胡牌、無花、無字、兩面聽」
        flag = not (self.is_自摸 or self._is_有花牌() or self._is_有字牌()) and self._is_兩面聽()
        if flag: return False
        # 檢查「是否為全順子 (明順)」
        if any(not meld.is_chow() for meld in self.melds):
            return False
        # 檢查「是否為全順子 (暗順)」
        hand17 = self.hand16 + ([self.last_tile_of_hand] if self.last_tile_of_hand else [])
        return TaiChecker.is_all_sequence_win(hand17)

    def _is_n暗刻(self, n) -> bool:
        """
        判斷是否為n暗刻（n組未副露的刻子）。

        需要屬性：
            hand: 手牌16張
            melds: 副露牌
        """
        hand17 = self.hand16 + ([self.last_tile_of_hand] if self.last_tile_of_hand else [])
        concealed_triplets_count = TaiChecker.count_concealed_triplets(hand17)
        for meld in self.melds:
            if meld.is_kong() and meld.is_concealed():
                concealed_triplets_count += 1
        return concealed_triplets_count >= n

    def is_五暗刻(self) -> bool:
        """
        判斷是否為五暗刻（五組未副露的刻子）。
        """
        return self._is_n暗刻(5)

    def is_四暗刻(self) -> bool:
        """
        判斷是否為四暗刻（四組未副露的刻子）。
        """
        return self._is_n暗刻(4)

    def is_三暗刻(self) -> bool:
        """
        判斷是否為三暗刻（三組未副露的刻子）。
        """
        return self._is_n暗刻(3)

    def _count_三元牌(self) -> tuple[int, int]:
        triplets, pairs = 0, 0

        hand176 = self.hand16 + ([self.last_tile_of_hand] if self.last_tile_of_hand else [])
        counter = Counter(hand176)
        dragons_count = dict(filter(lambda item: item[0].is_dragons(), counter.items()))
        for tile, c in dragons_count.items():
            match c:
                case n if n >= 3: triplets += 1
                case 2: pairs += 1

        for meld in self.melds:
            if not meld.is_chow() and meld.get_tiles()[0].is_dragons():
                triplets += 1
        return triplets, pairs

    def is_三元牌(self) -> int:
        triplets, pairs = self._count_三元牌()
        return triplets

    def is_小三元(self) -> bool:
        triplets, pairs = self._count_三元牌()
        return triplets == 2 and pairs == 1

    def is_大三元(self) -> bool:
        triplets, pairs = self._count_三元牌()
        return triplets == 3 and pairs == 0

    def _count_風牌(self) -> tuple[list[int], list[int]]:
        triplets, pairs = [0]*4, [0]*4

        hand176 = self.hand16 + ([self.last_tile_of_hand] if self.last_tile_of_hand else [])
        counter = Counter(hand176)
        winds_count = dict(filter(lambda item: item[0].is_winds(), counter.items()))
        for tile, c in winds_count.items():
            match c:
                case n if n >= 3: triplets[tile.rank-1] += 1
                case 2: pairs[tile.rank-1] += 1

        for meld in self.melds:
            if not meld.is_chow() and (tile:=meld.get_tiles()[0]).is_winds():
                triplets[tile.rank-1] += 1
        return triplets, pairs

    def is_風圈牌(self) -> bool:
        triplets, pairs = self._count_風牌()
        return triplets[self.round_wind] == True

    def is_風位牌(self) -> bool:
        triplets, pairs = self._count_風牌()
        return triplets[self.player_wind] == True

    def is_小四喜(self) -> bool:
        triplets, pairs = self._count_風牌()
        return sum(triplets) == 3 and sum(pairs) == 1

    def is_大四喜(self) -> bool:
        triplets, pairs = self._count_風牌()
        return sum(triplets) == 4 and sum(pairs) == 0

    def _is_同色(self) -> int:
        """
        回傳一色類型：
        0: 沒有
        1: 清一色（只有一種花色）
        2: 混一色（有字牌+一種花色）
        3: 字一色（全為字牌）
        """
        hand176 = self.hand16 + ([self.last_tile_of_hand] if self.last_tile_of_hand else [])
        for meld in self.melds:
            hand176.extend(meld.get_tiles())

        has_honor = any(t.is_honors() for t in hand176)
        suited_types = {t.type for t in hand176 if t.is_suited()}

        match (has_honor, len(suited_types)):
            case True, 0: return 3
            case True, 1: return 2
            case False, 1: return 1
        return 0

    def is_清一色(self) -> bool:
        return self._is_同色() == 1

    def is_混一色(self) -> bool:
        return self._is_同色() == 2

    def is_字一色(self) -> bool:
        return self._is_同色() == 3

    def is_第一巡(self) -> bool:
        return self.turn == 1

    def is_無人吃碰(self) -> bool:
        return not self.has_chow_pong

    def is_天胡(self) -> bool:
        return self.is_莊家() and self.is_第一巡() and self.is_門清() and self.is_自摸()

    def is_地胡(self) -> bool:
        return not self.is_莊家() and self.is_第一巡() and self.is_無人吃碰() and self.is_門清 and self.is_自摸()

    def is_人胡(self) -> bool:
        return not self.is_莊家() and self.is_第一巡() and self.is_無人吃碰() and self.is_門清() and not self.is_自摸()