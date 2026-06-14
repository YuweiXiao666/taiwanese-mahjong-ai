from utils.api_client import MahjongApiClient


class APIClient(MahjongApiClient):
    def __init__(self, base_url="http://127.0.0.1:8000"):
        super().__init__(base_url)

    def get_game_information(self, room_id):
        return super().get_game_infomation(room_id)