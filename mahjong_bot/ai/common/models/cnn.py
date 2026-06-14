import torch
import torch.nn as nn
import torch.nn.functional as F


def split_suits(x_2d):  # x_2d: (B, C, 34)

    manzu   = x_2d[..., 0:9]   # (B,C,9)
    pinzu   = x_2d[..., 9:18]  # (B,C,9)
    souzu   = x_2d[..., 18:27] # (B,C,9)
    wind    = x_2d[..., 27:31] # (B,C,4)
    dragon  = x_2d[..., 31:34] # (B,C,3)

    return manzu, pinzu, souzu, wind, dragon

def merge_suits(manzu, pinzu, souzu, wind, dragon):
    return torch.cat([manzu, pinzu, souzu, wind, dragon], dim=2) # (B,C,34)


class SuitConv1D(nn.Module):
    """
        Input:
            x: (B, C_in, 34)
        Output:
            z: (B, C_out, 34)
        
        1D 卷積：
            萬 / 筒 / 索: 長度 9, 三段共享 conv 權重
            風: 長度 4, 獨立 conv 權重
            元: 長度 3, 獨立 conv 權重
    """
    def __init__(self, c_in, c_out, k_main=3, k_wind=1, k_dragon=1, dilation=1):
        super().__init__()
        pad_main  = (k_main - 1) // 2 * dilation
        pad_wind = (k_wind - 1) // 2  * dilation
        pad_dragon = (k_dragon - 1) // 2  * dilation

        self.main_conv = nn.Conv1d(c_in, c_out, kernel_size=k_main, padding=pad_main, dilation=dilation)
        self.wind_conv = nn.Conv1d(c_in, c_out, kernel_size=k_wind, padding=pad_wind, dilation=dilation)
        self.dragon_conv = nn.Conv1d(c_in, c_out, kernel_size=k_dragon, padding=pad_dragon, dilation=dilation)

    def forward(self, x):  # x: (B, C_in, 34)

        manzu, pinzu, souzu, wind, dragon = split_suits(x)

        m = self.main_conv(manzu)
        p = self.main_conv(pinzu)
        s = self.main_conv(souzu)

        w = self.wind_conv(wind)
        d = self.dragon_conv(dragon)

        z = merge_suits(m, p, s, w, d)
        return z           # z: (B, C_out, 34)


class TileAxisEncoder(nn.Module):
    """
        Return:
            z: (B, out_dim=emb_dim)
    """
    def __init__(self, c_in, hidden=64, out_dim=128, k_main=3, k_wind=1, k_dragon=1):
        super().__init__()
        self.conv1 = SuitConv1D(c_in, hidden, k_main=k_main, k_wind=k_wind, k_dragon=k_dragon, dilation=1)
        self.conv2 = SuitConv1D(hidden, hidden, k_main=k_main, k_wind=k_wind, k_dragon=k_dragon, dilation=2)
        self.head  = nn.Sequential(
            nn.AdaptiveAvgPool1d(1),       # (B, hidden, 1, 1)
            nn.Flatten(),                  # (B, hidden)
            nn.Linear(hidden, out_dim),
            nn.ReLU(inplace=True)
        )

    def forward(self, x):
        h = F.relu(self.conv1(x))
        h = F.relu(self.conv2(h))
        z = self.head(h) # z: (B, out_dim=emb_dim)
        return z


class DiscardsEncoder(TileAxisEncoder):
    """河面 (B, C=4, 34)；值域 [0,1]"""
    def __init__(self, out_dim=128):
        super().__init__(c_in=4, hidden=64, out_dim=out_dim, k_main=3, k_wind=1, k_dragon=1)

class CHIEncoder(TileAxisEncoder):
    """吃平面 (B, C=4, 34)；值域 [0,1]"""
    def __init__(self, out_dim=128):
        super().__init__(c_in=4, hidden=64, out_dim=out_dim, k_main=3, k_wind=1, k_dragon=1)

class PONGEncoder(TileAxisEncoder):
    """碰平面 (B, C=4, 34)；值域 {0,1}"""
    def __init__(self, out_dim=128):
        super().__init__(c_in=4, hidden=64, out_dim=out_dim, k_main=3, k_wind=1, k_dragon=1)

class KONG_EXPOSEDEncoder(TileAxisEncoder):
    """明槓平面 (B, C=4, 34)；值域 {0,1}"""
    def __init__(self, out_dim=128):
        super().__init__(c_in=4, hidden=64, out_dim=out_dim, k_main=3, k_wind=1, k_dragon=1)

class KONG_CONCEALEDEncoder(TileAxisEncoder):
    """暗槓平面 (B, C=1, 34)；值域 {0,1}"""
    def __init__(self, out_dim=128):
        super().__init__(c_in=1, hidden=64, out_dim=out_dim, k_main=3, k_wind=1, k_dragon=1)

class HandSelfEncoder(TileAxisEncoder):
    """自家手牌平面 (B, C=1, 34)；值域 {0,1}"""
    def __init__(self, c_in=1, out_dim=128):
        super().__init__(c_in=c_in, hidden=64, out_dim=out_dim, k_main=3, k_wind=1, k_dragon=1)


class MahjongCNNEncoder(nn.Module):
    def __init__(self, out_dim=128):
        super().__init__()

        self.discards_enc = DiscardsEncoder(out_dim=out_dim)
        self.chi_enc   = CHIEncoder(out_dim=out_dim)
        self.pong_enc   = PONGEncoder(out_dim=out_dim)
        self.kong_exposed_enc   = KONG_EXPOSEDEncoder(out_dim=out_dim)
        self.kong_concealed_enc   = KONG_CONCEALEDEncoder(out_dim=out_dim)
        self.hand_self_enc  = HandSelfEncoder(c_in=1, out_dim=out_dim)

        fuse_in = out_dim * 6
        self.fuse = nn.Sequential(
            nn.Linear(fuse_in, 2*out_dim),
            nn.ReLU(inplace=True),
            nn.Linear(2*out_dim, out_dim),
            nn.ReLU(inplace=True),
        )

    def forward(self, discards, meld_chi, meld_pong, meld_kong_exposed, meld_kong_concealed_self, hand_self):
        """
            Return:
                z: (B, out_dim=emb_dim)
        """
        discards = self.add_batch(discards)
        meld_chi = self.add_batch(meld_chi)
        meld_pong = self.add_batch(meld_pong)
        meld_kong_exposed = self.add_batch(meld_kong_exposed)
        meld_kong_concealed_self = self.add_batch(meld_kong_concealed_self)
        hand_self = self.add_batch(hand_self)
        
        zs = []
        zs.append(self.discards_enc(discards))
        zs.append(self.chi_enc(meld_chi))
        zs.append(self.pong_enc(meld_pong))
        zs.append(self.kong_exposed_enc(meld_kong_exposed))
        zs.append(self.kong_concealed_enc(meld_kong_concealed_self))
        zs.append(self.hand_self_enc(hand_self))

        z = torch.cat(zs, dim=-1)
        z = self.fuse(z)
        return z
    
    def add_batch(self, x):
        if x.dim() == 2:
            x = x.unsqueeze(0)
        return x