class TileError(Exception):
    """專門用於牌相關錯誤的自訂例外類別"""
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message

class InvalidTileTypeError(TileError):
    """無效的牌類型錯誤"""
    def __init__(self, tile_type: str, tile_types: list):
        super().__init__(f"無效的牌類型: {tile_type} ，有效類型: {tile_types}")

class InvalidTileRankError(TileError):
    """無效的牌數字範圍錯誤"""
    def __init__(self, type_name: str, tile: str, min_rank: int = 1, max_rank: int = 9):
        super().__init__(f"{type_name}牌 {tile} 範圍是 {min_rank} 到 {max_rank}")


class MahjongError(Exception):
    """專案通用錯誤：領域/規則/操作等（可帶狀態碼）。"""
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


class RoomOperationError(MahjongError):
    """房間層級的操作/狀態錯誤（加入/離開/狀態切換等）。"""
    pass
