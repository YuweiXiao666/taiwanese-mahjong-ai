__all__ = ["get_full_info",
           "get_public_info",
           "visualize_public_info",
           "get_player_hand_info",
           "get_player_info"]

from models.players import Player
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from models.game import Round

def get_full_info(r: "Round") -> dict:
    """
    回傳完整遊戲資訊，在 get_public_info 基礎上，
    將玩家鳴牌/花牌替換為完整資訊（手牌、自風、副露、花牌、分數）
    """
    info = get_public_info(r)

    # 替換玩家資訊
    info["玩家資訊"] = [
        {
            "玩家ID": p.id,
            "自風": p.get_wind_type().value,
            "手牌": [str(t) for t in p.hand],
            "鳴牌": [[str(t) for t in m.get_tiles()] for m in p.get_melds(True)],
            "暗槓": [[str(t) for t in m.get_tiles()] for m in p.get_melds_2()],
            "花牌": [str(t) for t in p.bonus],
            "分數": getattr(p, "score", None)
        }
        for p in r.game.players
    ]

    # 移除原本公開資訊中的鳴牌/花牌（避免重複）
    info.pop("玩家鳴牌", None)
    info.pop("玩家花牌", None)

    return info

def get_public_info(r: "Round", exclude_player: int | Player | None = None) -> dict:
    """回傳目前回合的公開資訊（中文格式，適合前端顯示）"""
    if exclude_player:
        if isinstance(exclude_player, int):
            exclude_player = r.game.players[exclude_player]
        exclude_pid = exclude_player.id
    else:
        exclude_pid = -100000

    public_info = {}

    # 基本回合資訊
    public_info["場風"] = r.get_wind_type().value
    public_info["巡數"] = int(r.get_turn())
    public_info["目前玩家"] = {
        "玩家ID": r.current_player.id if r.current_player else None
    }

    # 捨牌紀錄（河面）
    public_info["河面"] = [
        {
            "玩家ID": player.id,
            "牌": str(tile)
        }
        for tile, player in zip(r.discarded_tiles, r.discarded_tiles_player)
    ]

    # 玩家資訊（主要給前端渲染用）
    public_info["玩家資訊"] = [
        {
            "玩家ID": p.id,
            "自風": p.get_wind_type().value,
            "花牌": [str(t) for t in p.bonus],
            "鳴牌": [[str(t) for t in m.tiles] for m in p.get_melds()],
            "暗槓數量": len(p.melds_2),
            "手牌數量": len(p.hand)
        }
        for p in r.game.players if p.id != exclude_pid
    ]

    # 最後一張打出的牌
    public_info["最後打出的牌"] = str(r.last_tile) if r.last_tile else None

    # 當前問題（動作階段）
    # 回報當前等待階段（例如：出牌/鳴牌），配合新的回合狀態屬性
    public_info["動作"] = getattr(r, "waiting_phase", None)

    return public_info

def visualize_public_info(r: "Round") -> str:
    """重新設計格式化目前回合的公開資訊（美觀、清晰）"""
    info = get_public_info(r)
    lines = []

    # 🎯 基本回合資訊
    lines.append("🎯 【回合資訊】")
    lines.append(f"  場風：{info['場風']}")
    lines.append(f"  巡數：第 {info['巡數']} 巡")
    lines.append(f"  當前玩家：玩家 {info['目前玩家']['玩家ID']}")
    if info.get("動作"):
        lines.append(f"  等待動作：{info['動作']}")
    lines.append("")

    # 👤 玩家資訊
    lines.append("👤 【玩家狀態】")
    for p in info["玩家資訊"]:
        lines.append(
            f"  玩家 {p['玩家ID']}｜自風：{p['自風']}｜手牌：{p['手牌數量']} 張｜暗槓：{p['暗槓數量']} 組"
        )
        lines.append(f"    🌸 花牌：{'、'.join(p['花牌']) if p['花牌'] else '無'}")
        lines.append(f"    🀄 鳴牌：{'、'.join(p['鳴牌']) if p['鳴牌'] else '無'}")
    lines.append("")

    # 🗑️ 河面（捨牌紀錄）
    lines.append("🗑️ 【捨牌紀錄】")
    if not info["河面"]:
        lines.append("  尚無任何棄牌")
    else:
        for entry in info["河面"]:
            lines.append(f"  玩家 {entry['玩家ID']} → {entry['牌']}")
    lines.append("")

    # 🧱 最後一張打出的牌
    if info.get("最後打出的牌"):
        lines.append(f"🧱 【最後打出的牌】{info['最後打出的牌']}")

    return "\n".join(lines)


def get_player_hand_info(r: "Round", player_id: int = None) -> dict:
    """
    取得玩家手牌資訊，包含副露（鳴牌）。

    Args:
        r (Round): 當前回合。
        player_id (int, optional): 玩家 ID（0~3），若為 None 則回傳全部玩家。

    Returns:
        dict: {player_id: [牌字串列表]} 或單一玩家的手牌列表。
    """
    player_hands = {}

    for player in r.game.players:
        pid = r.game.get_player_idx(player)
        hand_tiles = [str(tile) for tile in player.hand]
        meld_tiles = []

        for meld in player.get_melds():
            meld_tiles.extend([str(tile) for tile in meld.get_tiles()])

        full_hand = hand_tiles + meld_tiles
        player_hands[pid] = full_hand

    if player_id is not None:
        return player_hands.get(player_id, [])
    return player_hands

def get_player_info(r: "Round", player: int | Player) -> dict:
    """
    取得指定玩家的手牌資訊（手牌、副露、花牌分開），並加入自風。

    Args:
        r (Round): 當前回合。
        player (int | Player): 玩家 ID（0~3） or Player物件。

    Returns:
        dict: {
            "hand": [手牌字串列表],
            "melds": [[副露牌字串列表], ...],
            "flowers": [花牌字串列表],
            "wind": 自風（字串或數字）
        }
    """
    if isinstance(player, int): player = r.game.players[player]
    hand_tiles = [str(tile) for tile in player.hand]
    melds = [[str(tile) for tile in meld.get_tiles()] for meld in player.get_melds()]
    flowers = [str(tile) for tile in player.bonus]
    wind = player.get_wind_type().value
    return {
        "hand": hand_tiles,
        "melds": melds,
        "bonus": flowers,
        "wind": wind
    }