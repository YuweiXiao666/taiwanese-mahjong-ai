import requests

class MahjongApiClient:
    def __init__(self, base_url="http://127.0.0.1:8000"):
        self.base_url = base_url.rstrip("/")

    def create_room(self):
        resp = requests.post(f"{self.base_url}/rooms")
        return self._safe_json(resp)

    def list_rooms(self):
        resp = requests.get(f"{self.base_url}/rooms")
        return self._safe_json(resp)

    def get_room(self, room_id):
        resp = requests.get(f"{self.base_url}/rooms/{room_id}")
        return self._safe_json(resp)

    def human_join_room(self, room_id, player_id):
        resp = requests.post(f"{self.base_url}/rooms/{room_id}/join/human/{player_id}")
        return self._safe_json(resp)

    def ai_join_room(self, room_id):
        resp = requests.post(f"{self.base_url}/rooms/{room_id}/join/ai")
        return self._safe_json(resp)

    def delete_room(self, room_id):
        resp = requests.delete(f"{self.base_url}/rooms/{room_id}")
        return self._safe_json(resp)

    def start_game(self, room_id):
        resp = requests.post(f"{self.base_url}/games/{room_id}")
        return self._safe_json(resp)

    def get_game_infomation(self, room_id):
        resp = requests.get(f"{self.base_url}/games/{room_id}")
        return self._safe_json(resp)

    def get_public_information(self, room_id):
        resp = requests.get(f"{self.base_url}/games/{room_id}/public")
        return self._safe_json(resp)

    def get_player_information(self, room_id, player_id):
        resp = requests.get(f"{self.base_url}/games/{room_id}/players/{player_id}")
        return self._safe_json(resp)

    def player_action(self, room_id, player_id, action, tile=None):
        """
        發送玩家動作到後端。
        :param room_id: 房間ID
        :param player_id: 玩家ID
        :param action: 動作名稱（如 '出', '吃', '碰', '槓', '胡' 等）
        :param tile: (可選) 出牌、槓等動作的牌（如 '1萬'）
        """
        payload = {
            "玩家ID": player_id,
            "動作": action,
            "牌": tile
        }
        if tile is not None:
            payload["牌"] = tile
        resp = requests.post(f"{self.base_url}/games/{room_id}/action", json=payload)
        return self._safe_json(resp)

    def victory(self, room_id):
        resp = requests.get(f"{self.base_url}/games/{room_id}/victory")
        return self._safe_json(resp)

    def _safe_json(self, resp):
        try:
            return resp.json()
        except Exception as e:
            print(f"API response not JSON (status {resp.status_code}):", resp.text)
            return None