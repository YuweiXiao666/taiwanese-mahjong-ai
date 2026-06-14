import os


BASE_DIR = os.path.dirname(__file__)

files = [
    "EXECUTED_CHI.txt",
    "EXECUTED_PONG.txt",
    "GAME_OVER.txt",
    "GAME_START.txt",
    "GET_GAME_INFORMATION.txt",
    "GET_PLAYER_INFORMATION.txt",
    "GET_PUBLIC_INFORMATION.txt",
    "HU_REST_API.txt",
    "NEXT_PLAYER_TURN.txt",
    "PLAYER_ACTION_PHASE_CHI.txt",
    "PLAYER_ACTION_PHASE_HU.txt",
    "PLAYER_ACTION_PHASE_KONG.txt",
    "PLAYER_ACTION_PHASE_PONG.txt",
    "PLAYER_DISCARD_PHASE.txt",
    "PLAYER_DISCARD_PHASE_KONG_ADD.txt",
    "PLAYER_DISCARD_PHASE_KONG_CONCEALED.txt",
    "TEST_PLAYER_INFO.txt",
    "TEST_PUBLIC_INFO.txt"
]

raw_json_dict = {}
for file in files:
    file_name = os.path.splitext(file)[0]  # file_name: 檔案名稱
    file_path = os.path.join(BASE_DIR, file)
    with open(file_path, "r", encoding="utf-8") as f:
        raw_json_dict[file_name] = f.read()
