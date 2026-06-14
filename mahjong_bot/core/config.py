from datetime import datetime
import logging
import os

def setup_config() -> None:
    from models import Tile
    Tile.set_display_format(0)

    now = datetime.now()
    timestamp = now.strftime('%Y%m%d_%H%M%S') + f'_{int(now.microsecond):06d}'  # 毫秒補到三位數
    os.makedirs('logs', exist_ok=True)
    logging.basicConfig(
        filename=f"logs/mahjong_log_{timestamp}.txt",  # 檔案名稱
        level=logging.INFO,
        format='%(message)s',
        encoding='utf-8'
    )