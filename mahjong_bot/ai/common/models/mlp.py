import torch
import torch.nn as nn

class SmallMLP(nn.Module):
    def __init__(self, in_dim, out_dim, hidden_dim=None):
        super().__init__()
        if hidden_dim is None:
            hidden_dim = max(32, out_dim)
        self.net = nn.Sequential(
            nn.Linear(in_dim, hidden_dim),
            nn.ReLU(inplace=True),
            nn.Linear(hidden_dim, out_dim),
            nn.ReLU(inplace=True),
        )

    def forward(self, x):
        return self.net(x)


class MahjongMLPEncoder(nn.Module):
    def __init__(self, emb_dim=128):
        super().__init__()
        # 遊戲狀踏資訊
        # ----------------------------------------------------
        # 場風              : 4 # 遊戲開始後固定不變
        # 自風     (one hot): 4 # 遊戲開始後固定不變
        # 剩餘牌數 (正規化)  : 1 # 隨遊戲進行遞減 [0.0, 1.0]
        # 暗槓計數 (正規化)  : 4 # 四家的暗槓計數 [0.0, 1.0]
        # ----------------------------------------------------
        self.state_dim = 4 + 4 + 1 + 4
        
        # 遊戲結果資訊
        # ----------------------------------------------------
        # 當前玩家分數  (正規化): 1 # 只有在遊戲結束時才有值，平常為 0
        # 勝利玩家             : 4 # 只有在遊戲結束時才有值，平常為 0
        # 放槍玩家             : 4 # 只有在遊戲結束時才有值，平常為 0
        # 流局旗標             : 1 # 只有在遊戲結束時才有值，平常為 0
        # ----------------------------------------------------
        self.result_dim = 1 + 4 + 4 + 1 

        self.state_mlp =  SmallMLP(self.state_dim, emb_dim)
        self.result_mlp = SmallMLP(self.result_dim, emb_dim)

        # 最後融合層
        self.fuse_linear = nn.Linear(emb_dim * 2, emb_dim)
        self.activation = nn.ReLU(inplace=True)

    def forward(self, round_wind, wind_self, remain_tiles, meld_kong_concealed_count, score_self, win_flag, chuck_flag, draw_flag):

        round_wind = self.add_batch(round_wind)
        wind_self = self.add_batch(wind_self)
        remain_tiles = self.add_batch(remain_tiles)
        meld_kong_concealed_count = self.add_batch(meld_kong_concealed_count)
        score_self = self.add_batch(score_self)
        win_flag = self.add_batch(win_flag)
        chuck_flag = self.add_batch(chuck_flag)
        draw_flag = self.add_batch(draw_flag)
        
        state_info =  torch.cat([round_wind, wind_self, remain_tiles, meld_kong_concealed_count], dim=1)
        result_info = torch.cat([score_self, win_flag, chuck_flag, draw_flag], dim=1)

        state_emb = self.state_mlp(state_info)     # (B, emb_dim)
        result_emb  = self.result_mlp(result_info) # (B, emb_dim)

        # 拼接所有 embedding
        z = torch.cat([state_emb, result_emb], dim=-1)
        z = self.activation(self.fuse_linear(z))   # (B, emb_dim)
        return z
    
    def add_batch(self, x):
        if x.dim() == 1:
            x = x.unsqueeze(0)
        return x