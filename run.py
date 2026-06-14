import subprocess
import sys
import time

# 取得命令列參數
# 例如 python start.py mahjong 或 python start.py mahjong_bot
if len(sys.argv) < 2:
    print("請輸入參數(1~2)：\n1: mahjong 或\n2: mahjong_bot")
    sys.exit(1)

mode = sys.argv[1].lstrip("-")


# 第一個命令：啟動 uvicorn
if mode == "1":
    cmd_uvicorn = r".\venv\Scripts\activate && cd mahjong && uvicorn src.main:app --reload"
elif mode == "2":
    cmd_uvicorn = r".\venv\Scripts\activate && cd mahjong_bot && uvicorn src.main:app --reload"
else:
    print("參數錯誤，只能是 1 (mahjong) 或 2 (mahjong_bot)")
    sys.exit(1)

# 第二個命令：啟動 GUI
cmd_gui = r".\venv\Scripts\activate && python python_gui/start_window.py"

# 同時啟動
# uvicorn_proc = subprocess.Popen(cmd_uvicorn, shell=True)
# gui_proc = subprocess.Popen(cmd_gui, shell=True)
uvicorn_proc = subprocess.Popen(
    ['cmd', '/c', cmd_uvicorn],
    creationflags=subprocess.CREATE_NEW_CONSOLE
)
gui_proc = subprocess.Popen(
    ['cmd', '/c', cmd_gui],
    creationflags=subprocess.CREATE_NEW_CONSOLE
)

time.sleep(1)