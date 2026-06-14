from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from starlette.requests import Request
from utils.response import error_response
from src.common.rooms_data import RoomError
from errors import MahjongError
from contextlib import asynccontextmanager

import subprocess, sys, os
import json
from importlib import import_module

BOTS_FILE = os.path.join("bot", "bots.json")
process = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global process

    # ✅ 啟動時重設 bots.json
    with open(BOTS_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)

    # 啟動 Bot Manager
    process = subprocess.Popen([sys.executable, os.path.join("bot", "run.py")])
    print("✅ 已啟動 Bot Manager 子進程")

    yield  # 👈 交還控制權，FastAPI 正常運作

    # 關閉時
    if process and process.poll() is None:  # 確認還在跑
        process.terminate()  # 或用 process.send_signal(signal.SIGINT)
        print("🛑 Bot Manager 子進程已關閉")

# 創建 FastAPI 實例
# app = FastAPI(lifespan=lifespan)
app = FastAPI()


# ========== Global exception handlers to unify error responses ==========
@app.exception_handler(RoomError)
async def handle_room_error(request: Request, exc: RoomError):
    return error_response(str(exc), status_code=exc.status_code)


@app.exception_handler(ValueError)
async def handle_value_error(request: Request, exc: ValueError):
    # Business validation errors thrown by services/models
    return error_response(str(exc), status_code=400)


@app.exception_handler(MahjongError)
async def handle_domain_error(request: Request, exc: MahjongError):
    return error_response(str(exc), status_code=exc.status_code)


@app.exception_handler(HTTPException)
async def handle_http_exception(request: Request, exc: HTTPException):
    # Normalize FastAPI HTTPException to our response shape
    detail = exc.detail if isinstance(exc.detail, str) else "HTTP error"
    return error_response(detail, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    # Pydantic body/query/path validation errors
    return error_response("請求參數驗證失敗", status_code=422, errors=exc.errors())


modules = [
    "games",
    "rooms",
]

for module in modules:
    module = import_module(f"src.{module}")
    app.include_router(module.router)
    if hasattr(module, "ws_router"):
        app.include_router(module.ws_router)