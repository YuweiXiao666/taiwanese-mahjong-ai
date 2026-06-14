import asyncio
from pydantic import BaseModel
from fastapi import APIRouter, Body
from collections import Counter
import os
import json

from core.enums import WinType
from models import *
from src.common.rooms_data import (
    require_room,
    require_room_ready_to_start,
    require_game_started,
    require_player_in_game,
)
from utils import *
from src.games.engine import ActionEngine

BOTS_FILE = os.path.join("bot", "bots.json")

# 動作請求資料模型
class PlayerAction(BaseModel):
    玩家ID: int
    動作: str
    牌: str | list[str] | None = None

router = APIRouter(prefix="/games", tags=["games"])
manager = websocket_manager

# POST /games/{room_id}：開始遊戲
@router.post("/{room_id}")
async def start_game(room_id: int):
    room = require_room(room_id)
    require_room_ready_to_start(room)

    bots = []
    if os.path.exists(BOTS_FILE):
        with open(BOTS_FILE, "r", encoding="utf-8") as f:
            bots = json.load(f)

    for p in room.players:
        if p.id < 0:  # AI 玩家
            if [room_id, p.id] not in bots:
                bots.append([room_id, p.id])

    with open(BOTS_FILE, "w", encoding="utf-8") as f:
        json.dump(bots, f, ensure_ascii=False, indent=4)

    # await asyncio.sleep(1)
    room.set_status("遊玩中")
    game = Game(room.players, room_id)
    round_ = game.round
    room.game = game
    # 初始化回合（16 張規則：莊家 17，其餘 16）
    game.start()

    ####################################################################################################
    # test用
    # TC = TileFactory.create_from_string
    # MC = MeldFactory.create
    # game.players[0].hand = [TC(x) for x in ["1萬", "1萬", "1萬",
    #                                         "2萬", "2萬", "2萬",
    #                                         "3萬", "3萬", "3萬",
    #                                         "4萬", "4萬", "4萬",
    #                                         "5萬", "5萬", "5萬",
    #                                         "5萬", "6萬"]]
    # # game.players[0].melds = [MC([TC(x) for x in ["1條", "1條", "1條"]]),
    # #                          MC([TC(x) for x in ["2條", "2條", "2條"]]),]

    # game.players[1].hand = [TC(x) for x in ["1條", "1條", "1條",
    #                                         "2條", "2條", "2條",
    #                                         "3條", "3條", "3條",
    #                                         "4條", "5條", "6條",
    #                                         "5萬", "7萬", "3萬",
    #                                         "3萬"]]

    # game.players[2].hand = [TC(x) for x in ["1筒", "1筒", "1筒",
    #                                         "2筒", "2筒", "2筒",
    #                                         "3筒", "3筒", "3筒",
    #                                         "4筒", "4筒", "4筒",
    #                                         "6萬", "6萬", "5筒",
    #                                         "6筒"]]

    # game.round.set_phase_discard(game.players[0])  # 假設第一位玩家出牌
    ####################################################################################################

    # 取得初始公開資訊
    public_info = get_public_info(round_)

    # ✅ 推送 WebSocket 廣播：遊戲開始
    await manager.broadcast(room_id, {"type": "遊戲開始", "data": public_info})

    # ✅ 針對第一位出牌玩家（莊家）推播「輪到你出牌」
    first_player = round_.current_player
    actions = round_.allowed_actions.get(first_player.id, None)
    options = round_.allowed_options.get(first_player.id, None)

    ret = {
            "type": "輪到你出牌",
            "data": {
                "玩家ID": first_player.id,
                "已執行動作": [],
                "可執行動作": {
                    "可選動作": actions,
                    "選項": options,
                },
                "巡數": round_.turn,
            },
        }
    await manager.send_to_player(room_id, first_player.id, ret)

    # 也可以通知其他玩家目前等待出牌的是誰（可選）
    # await manager.send_to_other_players(room_id, first_player.id, {
    #     "type": "等待他人出牌",
    #     "data": {"玩家ID": first_player.id}
    # })

    return success_response(msg="遊戲開始", data=public_info)

# GET /games/{room_id}：查詢完整遊戲資訊（含所有玩家手牌、副露、分數等）
@router.get("/{room_id}")
async def get_game_infomation(room_id: int):
    """
    查詢完整遊戲資訊。
    - 包含所有玩家手牌、副露、花牌、分數等私密資訊。
    - 僅限管理員或本人可見，前端應做好權限控管。
    """
    # 檢查房間是否存在
    room = require_room(room_id)
    require_game_started(room)
    # 檢查遊戲是否正在進行
    # ensure_started already verifies state; no redundant check

    game: Game = room.game
    return success_response(msg="遊戲資訊取得成功", data=get_full_info(game.round))

# GET /games/{room_id}/public：查詢遊戲公開資訊（僅場風、巡數、捨牌紀錄、副露、花牌等，不含任何玩家手牌）
@router.get("/{room_id}/public")
async def get_public_infomation(room_id: int):
    """
    查詢遊戲公開資訊。
    - 僅包含場風、巡數、捨牌紀錄、副露、花牌等公開資訊。
    - 不包含任何玩家手牌、分數等私密資訊。
    """
    # 檢查房間是否存在
    room = require_room(room_id)
    require_game_started(room)
    # 檢查遊戲是否正在進行
    # ensure_started already verifies state; no redundant check

    game = room.game
    return success_response(msg="遊戲公開資訊取得成功", data=get_public_info(game.round))

@router.get("/{room_id}/players/{player_id}")
async def get_player_infomation(room_id: int, player_id: int):
    """
    查詢指定玩家的資訊。
    - 包含玩家手牌、副露、分數等私密資訊。
    - 僅限管理員或本人可見，前端應做好權限控管。
    """
    # 檢查房間是否存在
    room = require_room(room_id)
    require_game_started(room)
    # 檢查遊戲是否正在進行
    # ensure_started already verifies state; no redundant check

    game: Game = room.game
    player = require_player_in_game(room, player_id)
    tai_table, tai_count = game.round.get_player_tai(player)
    res = player.to_dict()
    res.update({
        "台數表": tai_table,
        "台數": tai_count,
    })
    return success_response(msg="玩家資訊取得成功", data=res)

@router.post("/{room_id}/action")
async def player_action(room_id: int, data: PlayerAction = Body(...)):
    """
    玩家執行動作。
    - 包含出牌、碰、槓等動作。
    - 需要驗證玩家身份與遊戲狀態。
    """
    # 檢查房間是否存在
    room = require_room(room_id)
    require_game_started(room)
    # 檢查遊戲是否正在進行
    # ensure_started already verifies state; no redundant check

    game: Game = room.game
    round_ = game.round
    engine = ActionEngine(game)

    # 處理玩家動作
    req = data.model_dump()
    result = engine.handle_action(room_id, req)
    print("=============== 動作結果:", result)
    player_id = result["玩家ID"]
    all_players_id = [p.id for p in game.players]
    # 推播更新
    ret = {}
    zero_claim = False
    match result.get("動作"):
        case "出牌":
            # 出牌後，更新所有玩家的公開資訊
            for p_id in all_players_id:
                actions = round_.allowed_actions.get(p_id, None)
                options = round_.allowed_options.get(p_id, None)
                ret = {
                    "type": "取得玩家動作結果",
                    "data": {
                        "玩家ID": result["玩家ID"],
                        "已執行動作": [{
                            "動作": result["動作"],
                            "牌": result["牌"],
                        }],
                        "可執行動作": {
                            "可選動作": actions,
                            "選項": options,
                        },
                        "巡數": round_.turn,
                    }
                }
                await manager.send_to_player(room_id, p_id, ret)

        case "槓牌":
            for p_id in all_players_id:
                actions = round_.allowed_actions.get(p_id, None)
                options = round_.allowed_options.get(p_id, None)
                ret = {
                    "type": "取得玩家動作結果",
                    "data": {
                        "玩家ID": result["玩家ID"],
                        "已執行動作": [{
                            "動作": result["動作"],
                            "牌": result["牌"] if p_id == player_id or not result.get("暗槓") else None,
                        }],
                        "可執行動作": {
                            "可選動作": actions,
                            "選項": options,
                        },
                        "巡數": round_.turn,
                    }
                }
                if result["摸牌"]:
                    ret["data"]["已執行動作"].append({
                        "動作": "摸牌",
                        "牌": result["摸牌"] if p_id == player_id else None,
                    })
                else:
                    ret["type"] = "遊戲結束"
                    ret["data"]["已執行動作"].append({
                        "動作": "流局",
                        "牌": None
                    })
                await manager.send_to_player(room_id, p_id, ret)

        case "明槓":
            if result["鳴牌結果"]["玩家ID"] is not None:
                # 如果可執行玩家都執行完動作
                for p_id in all_players_id:
                    actions = round_.allowed_actions.get(p_id, None)
                    options = round_.allowed_options.get(p_id, None)
                    ret = {
                        "type": "取得玩家動作結果",
                        "data": {
                            "玩家ID": result["鳴牌結果"]["玩家ID"],
                            "已執行動作": [{
                                "動作": result["鳴牌結果"]["動作"],
                                "牌": result["牌"],
                            }],
                            "可執行動作": {
                                "可選動作": actions,
                                "選項": options,
                            },
                            "巡數": round_.turn
                        }
                    }
                    if result["摸牌"]:
                        ret["data"]["已執行動作"].append({
                            "動作": "摸牌",
                            "牌": result["摸牌"] if p_id == result["鳴牌結果"]["玩家ID"] else None,
                        })
                    else:
                        ret["type"] = "遊戲結束"
                        ret["data"]["已執行動作"].append({
                            "動作": "流局",
                            "牌": None
                        })
                    await manager.send_to_player(room_id, p_id, ret)

        case "碰牌":
            if result["鳴牌結果"]["玩家ID"] is not None:
                # 如果可執行玩家都執行完動作
                for p_id in all_players_id:
                    actions = round_.allowed_actions.get(p_id, None)
                    options = round_.allowed_options.get(p_id, None)
                    ret = {
                        "type": "取得玩家動作結果",
                        "data": {
                            "玩家ID": result["鳴牌結果"]["玩家ID"],
                            "已執行動作": [{
                                "動作": result["鳴牌結果"]["動作"],
                                "牌": chow if (chow:=result["鳴牌結果"]["吃牌"]) else result["牌"],
                            }],
                            "可執行動作": {
                                "可選動作": actions,
                                "選項": options,
                            },
                            "巡數": round_.turn,
                        }
                    }
                    if result["鳴牌結果"]["動作"] in ["槓牌", "明槓"]:
                        if result["摸牌"]:
                            ret["data"]["已執行動作"].append({
                                "動作": "摸牌",
                                "牌": result["摸牌"] if p_id == result["鳴牌結果"]["玩家ID"] else None,
                            })
                        else:
                            ret["type"] = "遊戲結束"
                            ret["data"]["已執行動作"].append({
                                "動作": "流局",
                                "牌": None
                            })
                    await manager.send_to_player(room_id, p_id, ret)

        case "過牌":
            if result["鳴牌結果"]["玩家ID"] is not None:
                for p_id in all_players_id:
                    actions = round_.allowed_actions.get(p_id, None)
                    options = round_.allowed_options.get(p_id, None)
                    ret = {
                        "type": "取得玩家動作結果",
                        "data": {
                            "玩家ID": result["鳴牌結果"]["玩家ID"],
                            "已執行動作": [{
                                "動作": result["鳴牌結果"]["動作"],
                                "牌": chow if (chow:=result["鳴牌結果"]["吃牌"]) else result["牌"],
                            }],
                            "可執行動作": {
                                "可選動作": actions,
                                "選項": options,
                            },
                            "巡數": round_.turn,
                        }
                    }
                    if result["鳴牌結果"]["動作"] in ["槓牌", "明槓"]:
                        if result["摸牌"]:
                            ret["data"]["已執行動作"].append({
                                "動作": "摸牌",
                                "牌": result["摸牌"] if p_id == result["鳴牌結果"]["玩家ID"] else None,
                            })
                        else:
                            ret["type"] = "遊戲結束"
                            ret["data"]["已執行動作"].append({
                                "動作": "流局",
                                "牌": None
                            })
                    await manager.send_to_player(room_id, p_id, ret)
            elif round_.phase == "出牌":
                zero_claim = True
        case "吃牌":
            if result["鳴牌結果"]["玩家ID"] is not None:
                # 如果可執行玩家都執行完動作
                for p_id in all_players_id:
                    actions = round_.allowed_actions.get(p_id, None)
                    options = round_.allowed_options.get(p_id, None)
                    ret = {
                        "type": "取得玩家動作結果",
                        "data": {
                            "玩家ID": result["鳴牌結果"]["玩家ID"],
                            "已執行動作": [{
                                "動作": result["鳴牌結果"]["動作"],
                                "牌": chow if (chow:=result["鳴牌結果"]["吃牌"]) else result["牌"],
                            }],
                            "可執行動作": {
                                "可選動作": actions,
                                "選項": options,
                            },
                            "巡數": round_.turn,
                        }
                    }
                    if result["鳴牌結果"]["動作"] in ["槓牌", "明槓"]:
                        if result["摸牌"]:
                            ret["data"]["已執行動作"].append({
                                "動作": "摸牌",
                                "牌": result["摸牌"] if p_id == result["鳴牌結果"]["玩家ID"] else None,
                            })
                        else:
                            ret["type"] = "遊戲結束"
                            ret["data"]["已執行動作"].append({
                                "動作": "流局",
                                "牌": None
                            })
                    await manager.send_to_player(room_id, p_id, ret)
        case "自摸":
            print(f"玩家自摸，遊戲結束 {round_.victory.winner.id}, {round_.victory.win_type.value}, {round_.victory.winning_tile}")
            if round_.victory:
                ret = {
                    "type": "遊戲結束",
                    "data": {
                        "玩家ID": round_.victory.winner.id,
                        "已執行動作": [{
                            "動作": result["動作"],
                            "牌": result["牌"],
                        }],
                        "可執行動作": {
                            "可選動作": None,
                            "選項": None,
                        },
                        "巡數": round_.turn,
                    }
                }
                await manager.broadcast(room_id, ret)

        case "胡牌":
            print(f"玩家胡牌，遊戲結束 {round_.victory.winner.id}, {round_.victory.win_type.value}, {round_.victory.winning_tile}")
            if round_.victory:
                ret = {
                    "type": "遊戲結束",
                    "data": {
                        "玩家ID": round_.victory.winner.id,
                        "已執行動作": [{
                            "動作": result["動作"],
                            "牌": result["牌"],
                        }],
                        "可執行動作": {
                            "可選動作": None,
                            "選項": None,
                        },
                        "巡數": round_.turn,
                    }
                }
                await manager.broadcast(room_id, ret)

    if round_.phase == "鳴牌" and not round_.phase_actor_ids or zero_claim:
        next_player = round_.current_player
        draw_tile = result.get("摸牌", None)
        if not zero_claim:
            # 無人可鳴牌，進入下一位玩家的摸牌階段
            next_player = round_.next_player()
            draw_tile = round_.set_phase_draw(next_player)

        # 推播給非摸牌玩家
        ret1 = {
            "type": "輪到下一位玩家",
            "data": {
                "玩家ID": next_player.id,
                "已執行動作": [{
                    "動作": "摸牌",
                    "牌": None
                }],
                "可執行動作": {
                    "可選動作": None,
                    "選項": None,
                },
                "巡數": round_.turn,
            },
        }

        # 推播給摸牌/出牌玩家
        actions = round_.allowed_actions.get(next_player.id, None)
        options = round_.allowed_options.get(next_player.id, None)
        ret2 = {
            "type": "輪到你出牌",
            "data": {
                "玩家ID": next_player.id,
                "已執行動作": [{
                    "動作": "摸牌",
                    "牌": tile_to_str(draw_tile)
                }],
                "可執行動作": {
                    "可選動作": actions,
                    "選項": options,
                },
                "巡數": round_.turn,
            },
        }

        if draw_tile:
            # 推播給非摸牌玩家
            await manager.send_to_other_players(room_id, next_player.id, ret1)
            # 推播給摸牌/出牌玩家
            await manager.send_to_player(room_id, next_player.id, ret2)
        else:
            # 如果回傳 None，遊戲結束（流局）
            ret1["type"] = "遊戲結束"
            ret1["data"]["已執行動作"][0]["動作"] = "流局"
            await manager.broadcast(room_id, ret1)

    ####################################################################################################
    # print
    print(f"=============== phase: {game.round.phase}")
    print(f"===== phase_actor_ids: {game.round.phase_actor_ids}")
    print(f"===== allowed_actions: {game.round.allowed_actions}")
    print(f"===== allowed_options: {game.round.allowed_options}")
    ####################################################################################################


    res = {
        "玩家ID": result["玩家ID"],
        "動作": result["動作"],
        "牌": result["牌"],
    }
    match result.get("動作"):
        case "吃牌" | "碰牌" | "明槓" | "過牌":
            if len(round_.phase_claim_pids):
                res["尚未執行玩家ID"] = round_.get_remaining_actors()
    return success_response(msg="動作執行成功", data=res)

@router.get("/{room_id}/victory")
async def victory(room_id: int):
    # 檢查房間是否存在
    room = require_room(room_id)
    require_game_started(room)

    game: Game = room.game
    round_ = game.round
    if not round_.is_game_over:
        return error_response(msg="遊戲尚未結束")

    vt = round_.victory
    if vt.win_type is not WinType.NO_WIN:
        res = {
            "玩家ID": vt.winner.id,
            "勝利類型": vt.win_type.value,
            "放槍玩家ID": vt.chuck_player.id if vt.chuck_player else None,
            "胡牌的牌": tile_to_str(vt.winning_tile) if vt.winning_tile else None,
            "手牌": [tile_to_str(t) for t in vt.tiles],
            "鳴牌": [tiles_to_str(meld.tiles) for meld in vt.melds],
            "台數": vt.tai_count,
            "台數表": vt.tai_dict,
            "巡數": round_.turn,
        }
    else:
        res = {
            "勝利類型": vt.win_type.value,
            "巡數": round_.turn,
        }
    return success_response(msg="遊戲結束資訊取得成功", data=res)