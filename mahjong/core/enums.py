__all__ = [
    'TileType',
    'WindType',
    'DragonType',
    'ChiNumber',
    'BonusType',
    'Question',
    'MeldType',
    'KongType',
    'WinType'
]

from enum import Enum

# 定義花色
class TileType(Enum):
    """麻將牌種類 Enum"""

    CHARACTERS = "萬"  #: 數牌：萬子
    DOTS = "筒"        #: 數牌：筒子
    BAMBOOS = "條"     #: 數牌：索子
    WINDS = "風"       #: 字牌：東南西北
    DRAGONS = "元"     #: 字牌：中發白（三元牌）
    FLOWERS = "花"     #: 花牌
    SEASONS = "季"     #: 花牌：春夏秋冬

    @classmethod
    def suited(cls):
        """數牌：萬、筒、條"""
        return [cls.CHARACTERS, cls.DOTS, cls.BAMBOOS]

    @classmethod
    def honors(cls):
        """字牌：風、三元"""
        return [cls.WINDS, cls.DRAGONS]

    @classmethod
    def bonus(cls):
        """花牌：花、季"""
        return [cls.FLOWERS, cls.SEASONS]

    @classmethod
    def all_types(cls):
        """回傳所有牌種"""
        return list(cls)

    @classmethod
    def sort_order(cls):
        return {
            cls.CHARACTERS: 0,
            cls.DOTS: 1,
            cls.BAMBOOS: 2,
            cls.WINDS: 3,
            cls.DRAGONS: 4,
            cls.FLOWERS: 5,
            cls.SEASONS: 6,
        }

# 定義風牌方向
class WindType(Enum):
    EAST = "東"
    SOUTH = "南"
    WEST = "西"
    NORTH = "北"

    @classmethod
    def all_types(cls):
        """回傳所有風牌方向"""
        return list(cls)

class DragonType(Enum):
    RED = "紅中"
    GREEN = "青發"
    WHITE = "白板"

    @classmethod
    def all_types(cls):
        """回傳所有三元牌"""
        return list(cls)

class BonusType(Enum):
    PLUM_BLOSSOM = "梅"
    ORCHID = "蘭"
    CHRYSANTHEMUM = "菊"
    BAMBOO = "竹"
    SPRING = "春"
    SUMMER = "夏"
    AUTUMN = "秋"
    WINTER = "冬"

    @classmethod
    def all_flower_types(cls):
        """回傳所有花牌"""
        return list(cls)[:4]

    @classmethod
    def all_season_types(cls):
        """回傳所有花牌及季牌"""
        return list(cls)[4:]

    @classmethod
    def all_types(cls):
        """回傳所有花牌"""
        return list(cls)

class ChiNumber(Enum):
    """中文與全形數字對應"""
    ONE   = ("一", "１")
    TWO   = ("二", "２")
    THREE = ("三", "３")
    FOUR  = ("四", "４")
    FIVE  = ("五", "５")
    SIX   = ("六", "６")
    SEVEN = ("七", "７")
    EIGHT = ("八", "８")
    NINE  = ("九", "９")

    def __init__(self, chinese: str, fullwidth: str):
        self.chinese = chinese
        self.fullwidth = fullwidth

    @classmethod
    def all_chinese(cls):
        """回傳所有中文數字"""
        return [member.chinese for member in cls]

    @classmethod
    def all_fullwidth(cls):
        """回傳所有全形數字"""
        return [member.fullwidth for member in cls]

    @classmethod
    def all_types(cls):
        """回傳所有數字"""
        return list(cls)

    @classmethod
    def to_rank(cls, value: str) -> int:
        for i, member in enumerate(cls, 1):
            if value in (member.chinese, member.fullwidth, str(i)):
                return i
        raise ValueError(f"無法轉換為rank: {value}")

class Question(Enum):
    打什麼牌 = 1
    是否鳴牌 = 2
    是否搶槓胡牌 = 3
    是否自摸胡牌 = 4
    是否胡牌 = 5
    摸牌 = 6
    是否加槓或暗槓 = 7
    補花 = 8
    補牌 = 9

    @classmethod
    def passive_response_questions(cls):
        """需要可操作玩家列表的問題"""
        return [
            cls.是否加槓或暗槓,
            cls.是否鳴牌,
            cls.是否自摸胡牌,
            cls.是否胡牌
        ]

    @classmethod
    def need_actionable_lst(cls):
        return [
            cls.打什麼牌,
            cls.是否胡牌,
            cls.是否鳴牌,
            cls.是否自摸胡牌,
            cls.是否加槓或暗槓,
        ]

class MeldType(Enum):
    """鳴牌類型"""
    CHOW = "吃"
    PONG = "碰"
    KONG = "槓"
    WIN = "胡"

    @classmethod
    def sort_order(cls):
        return {
            cls.WIN: 3,
            cls.KONG: 2,
            cls.PONG: 1,
            cls.CHOW: 0
        }

class KongType(Enum):
    明槓 = "明槓"
    EXPOSED = "明槓"
    暗槓 = "暗槓"
    CONCEALED = "暗槓"
    加槓 = "加槓"
    ADDED = "加槓"

class WinType(Enum):
    NO_WIN = "流局"
    SELF_DRAW = "自摸"
    WIN_ON_DISCARD = "胡牌"
    NO = "無"