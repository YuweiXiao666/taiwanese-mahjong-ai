import torch
import gymnasium as gym
import asyncio

from ai.common.data.raw_json import raw_json_dict
from ai.common.loggers import setup_logger
from ai.common.clients import APIClient, WSClient
from ai.common.loaders import JsonLoader
from ai.common.adapters import GameStateAdapter
from ai.common.keys import ObservationKey as OBSKey
from ai.envs.mahjong import MahjongEnv, CustomWrapper
from ai.agents import PPOAgent
from ai.common.models import MahjongMLPEncoder, MahjongCNNEncoder

ws_list = [
    # "EXECUTED_CHI",
    # "EXECUTED_PONG",
    # "GAME_OVER",
    # "GAME_START",
    # "NEXT_PLAYER_TURN",
    # "PLAYER_ACTION_PHASE_CHI",
    # "PLAYER_ACTION_PHASE_HU",
    # "PLAYER_ACTION_PHASE_KONG",
    # "PLAYER_ACTION_PHASE_PONG",
    # "PLAYER_DISCARD_PHASE",
    "PLAYER_DISCARD_PHASE_KONG_ADD"
    "PLAYER_DISCARD_PHASE_KONG_CONCEALED"
]
api_list = [
    "GET_GAME_INFORMATION",
    "GET_PLAYER_INFORMATION",
    "GET_PUBLIC_INFORMATION",
    "HU_REST_API",
]

state_adapter = GameStateAdapter()
api_client = APIClient()
logger = None

env = gym.make("gymnasium_env/MahjongEnv-v0")
env = CustomWrapper(env)
env.observation = state_adapter.observation

mlp_enc = MahjongMLPEncoder()
cnn_enc = MahjongCNNEncoder()
ppo_agent = PPOAgent()

def flow_test():
    logger = setup_logger("log")
    test_websocket(True)
    # test_game()
    # test_discard_phase(True)
    # test_kong(True)
    # test_env_reset()
    # test_mlp(True)
    # test_cnn(True)
    # test_ppo_fuse(True)
    # test_ppo_forward(True)
    # test_ppo_select_action(True)

def test_websocket(to_console: bool = False):
    ws_url = "ws://127.0.0.1:8000/ws"
    room_id = 1
    player_id = -1
    player_connection_url = f"{ws_url}/games/{room_id}?player_id={player_id}"
    ws_client = WSClient(player_connection_url)
    asyncio.run(ws_client.connect())
    print(ws_client.connect)
    print(ws_client.close)
    asyncio.run(ws_client.close())
    print(ws_client.connect)
    print(ws_client.close)
    print("test complete!")

def test_game(to_console: bool = False):
    raw_json = raw_json_dict.get("GAME_START")
    evttype, data = JsonLoader.load_ws_json(raw_json)
    state_adapter.handle_game_start(data=data) # handle game_start

    raw_json = raw_json_dict.get("TEST_PLAYER_INFO")
    msgtype, data = JsonLoader.load_api_json(raw_json)
    state_adapter.handle_hand_self(data)       # handle hand_self

    raw_json = raw_json_dict.get("TEST_PUBLIC_INFO")
    msgtype, data = JsonLoader.load_api_json(raw_json)
    state_adapter.handle_discards(data)        # handle_discards
    state_adapter.handle_wind_self(data, 1)    # handle_wind_self
    state_adapter.handle_meld(data)            # handle_meld

    if to_console:
        print("hand_self:", state_adapter.game_state.get(OBSKey.HAND_SELF))
        print("discards:", state_adapter.game_state.get(OBSKey.DISCARDS))
        print("wind_self:", state_adapter.game_state.get(OBSKey.WIND_SELF))
        print("last_played_tile:", state_adapter.game_state.get(OBSKey.LAST_PLAYED_TILE))
        print("meld_chi:", state_adapter.game_state.get(OBSKey.MELD_CHI))
        print("meld_pong:", state_adapter.game_state.get(OBSKey.MELD_PONG))
        print("meld_kong:", state_adapter.game_state.get(OBSKey.MELD_KONG_EXPOSED))
        print("meld_kong_concealed_count:", state_adapter.game_state.get(OBSKey.MELD_KONG_CONCEALED_COUNT))

def test_discard_phase(to_console: bool = False):
    raw_json = raw_json_dict.get("PLAYER_DISCARD_PHASE")
    evttype, data = JsonLoader.load_ws_json(raw_json)
    state_adapter.handle_phase(data)
    obs = state_adapter.observation
    action_mask = obs[OBSKey.PLAYER_VIEW][OBSKey.ACTION_MASK]
    
    if to_console:
        print("action_mask:", state_adapter.game_state.get(OBSKey.ACTION_MASK))
        print(type(action_mask))
        print(action_mask[0])
        print(action_mask[0].shape)

def test_kong(to_console: bool = False):
    raw_json = raw_json_dict.get("PLAYER_DISCARD_PHASE_KONG_ADD")
    _, data = JsonLoader.load_ws_json(raw_json)
    state_adapter.handle_phase(data)
    if to_console: print(state_adapter.aciton_adapter.available_actions)
    raw_json = raw_json_dict.get("PLAYER_DISCARD_PHASE_KONG_CONCEALED")
    _, data = JsonLoader.load_ws_json(raw_json)
    state_adapter.handle_phase(data)
    if to_console: print(state_adapter.aciton_adapter.available_actions)

def test_env_reset(to_console: bool = False):
    env._on_update_state()
    obs, info = env.reset()
    if to_console:
        print(obs, info)

def test_mlp(to_console: bool = False):
    round_wind = state_adapter.game_state.get(OBSKey.ROUND_WIND)
    wind_self = state_adapter.game_state.get(OBSKey.WIND_SELF)
    remain_tiles = state_adapter.game_state.get(OBSKey.REMAIN_TILES)
    meld_kong_concealed_count = state_adapter.game_state.get(OBSKey.MELD_KONG_CONCEALED_COUNT)
    score_self = state_adapter.game_state.get(OBSKey.SCORE_SELF)
    win_flag = state_adapter.game_state.get(OBSKey.WIN_FLAG)
    chuck_flag = state_adapter.game_state.get(OBSKey.CHUCK_FLAG)
    draw_flag = state_adapter.game_state.get(OBSKey.DRAW_FLAG)

    if to_console:
        print(remain_tiles)

    round_wind = torch.tensor(round_wind, dtype=torch.float32)
    wind_self = torch.tensor(wind_self, dtype=torch.float32)
    remain_tiles = torch.tensor(remain_tiles, dtype=torch.float32)
    meld_kong_concealed_count = torch.tensor(meld_kong_concealed_count, dtype=torch.float32)
    score_self = torch.tensor(score_self, dtype=torch.float32)
    win_flag = torch.tensor(win_flag, dtype=torch.float32)
    chuck_flag = torch.tensor(chuck_flag, dtype=torch.float32)
    draw_flag = torch.tensor(draw_flag, dtype=torch.float32)
    
    if to_console:
        print(round_wind.shape)
        print(wind_self.shape)
        print(remain_tiles.shape)
        print(meld_kong_concealed_count.shape)
        print(score_self.shape)
        print(win_flag.shape)
        print(chuck_flag.shape)
        print(draw_flag.shape)

    z = mlp_enc.forward(
        round_wind=round_wind,
        wind_self=wind_self,
        remain_tiles=remain_tiles,
        meld_kong_concealed_count=meld_kong_concealed_count,
        score_self=score_self,
        win_flag=win_flag,
        chuck_flag=chuck_flag,
        draw_flag=draw_flag
    )

    if to_console:
        print(z)
        print(z.shape)

def test_cnn(to_console: bool = False):
    discards = state_adapter.game_state.get(OBSKey.DISCARDS)
    meld_chi = state_adapter.game_state.get(OBSKey.MELD_CHI)
    meld_pong = state_adapter.game_state.get(OBSKey.MELD_PONG)
    meld_kong_exposed = state_adapter.game_state.get(OBSKey.MELD_KONG_EXPOSED)
    meld_kong_concealed_self = state_adapter.game_state.get(OBSKey.MELD_KONG_CONCEALED_SELF)
    hand_self = state_adapter.game_state.get(OBSKey.HAND_SELF)

    discards = torch.tensor(discards, dtype=torch.float32)
    meld_chi = torch.tensor(meld_chi, dtype=torch.float32)
    meld_pong = torch.tensor(meld_pong, dtype=torch.float32)
    meld_kong_exposed = torch.tensor(meld_kong_exposed, dtype=torch.float32)
    meld_kong_concealed_self = torch.tensor(meld_kong_concealed_self, dtype=torch.float32)
    hand_self = torch.tensor(hand_self, dtype=torch.float32)

    if to_console:
        print(discards.shape)
        print(meld_chi.shape)
        print(meld_pong.shape)
        print(meld_kong_exposed.shape)
        print(meld_kong_concealed_self.shape)
        print(hand_self.shape)
    
    z = cnn_enc.forward(
        discards=discards,
        meld_chi=meld_chi,
        meld_pong=meld_pong,
        meld_kong_exposed=meld_kong_exposed,
        meld_kong_concealed_self=meld_kong_concealed_self,
        hand_self=hand_self
    )
    if to_console:
        print(z)
        print(z.shape)

def test_ppo_fuse(to_console: bool = False):
    obs = state_adapter.observation
    z, _ = ppo_agent.encode_state(obs)
    if to_console:
        print(z)
        print(z.shape)

def test_ppo_forward(to_console: bool = False):
    obs = state_adapter.observation

    ppo_agent.reset()
    (action_type, variant, tile), v_seq, _ = ppo_agent.forward(obs)
    h = ppo_agent.h[0]
    c = ppo_agent.h[1]
    
    if to_console:
        print("action_type = ", action_type)
        print("variant = ", variant)
        print("tile = ", tile)
        print("v_seq = ", v_seq)
        print("h = ", h)
        print("c = ", c)
        print(action_type.shape)
        print(variant.shape)
        print(tile.shape)
        print(v_seq.shape)
        print(h.shape)
        print(c.shape)

def test_ppo_select_action(to_console: bool = False):
    obs = state_adapter.observation
    (action_type, variant, tile), logprob_sum, v = ppo_agent.select_action(obs)
    
    if to_console:
        print(action_type,variant,tile)
        print("logprob_sum = ",logprob_sum)
        print("state_value = ",v)


def get_raw_json():
    resp = api_client.get_player_information(1,1)
    logger.info(resp)
    resp = api_client.get_player_information(1,-1)
    logger.info(resp)
    resp = api_client.get_player_information(1,-2)
    logger.info(resp)
    resp = api_client.get_player_information(1,-3)
    logger.info(resp)
    resp = api_client.get_public_information(1)
    logger.info(resp)