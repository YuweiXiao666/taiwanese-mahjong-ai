import requests

BASE_URL = "http://127.0.0.1:8000"  # 改成你的後端地址

def create_room():
    resp = requests.post(f"{BASE_URL}/rooms")
    resp.raise_for_status()
    return resp.json()

def join_human(room_id, player_id):
    resp = requests.post(f"{BASE_URL}/rooms/{room_id}/join/human/{player_id}")
    resp.raise_for_status()
    return resp.json()

def join_ai(room_id):
    resp = requests.post(f"{BASE_URL}/rooms/{room_id}/join/ai")
    resp.raise_for_status()
    return resp.json()

def start_game(room_id):
    resp = requests.post(f"{BASE_URL}/games/{room_id}")
    resp.raise_for_status()
    return resp.json()

def get_game_state(room_id):
    url = f"{BASE_URL}/games/{room_id}"
    response = requests.get(url)
    response.raise_for_status()
    return response.json()




