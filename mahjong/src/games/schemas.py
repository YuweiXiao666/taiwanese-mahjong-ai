from pydantic import BaseModel, Field
from typing import Literal, List, Dict, Optional, Any

ActionType = Literal["出", "過", "胡", "鳴", "槓"]

class ActionReq(BaseModel):
    玩家ID: int = Field(..., description="發動行動的玩家")
    動作: ActionType
    牌: Optional[Any] = Field(None, description="出牌用字串；吃/碰/槓用陣列")
    附註: Optional[Dict[str, str]] = Field(None, description="吃類型: 左/中/右；槓類型: 明/加/暗")

class AskPayload(BaseModel):
    type: Literal["請求動作"]
    data: Dict[str, Any]

class DoPayload(BaseModel):
    type: Literal["執行動作"]
    data: Dict[str, Any]

class StartPayload(BaseModel):
    type: Literal["遊戲開始"]
    data: Dict[str, Any]

class SettlePayload(BaseModel):
    type: Literal["結算"]
    data: Dict[str, Any]
