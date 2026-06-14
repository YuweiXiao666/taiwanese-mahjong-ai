import os
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime


from ai.common.models import MahjongCNNEncoder, MahjongMLPEncoder, RolloutBuffer
from ai.common.keys import ObservationKey as OBSKey


class PPOAgent(nn.Module):
    # === Hyperparameters ===
    GAMMA = 0.99          # discount factor
    LAMBDA = 0.95         # GAE smoothing
    CLIP_EPS = 0.2        # PPO clipping
    VALUE_COEF = 0.5      # value loss coefficient
    ENTROPY_COEF = 0.01   # entropy bonus
    MAX_GRAD_NORM = 0.5   # gradient clipping
    
    directory = "logs/PPO_preTrained/"
    filename = f"PPO_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pth"
    if not os.path.exists(directory): os.makedirs(directory)

    def __init__(
        self,
        emb_dim=128,
        lstm_dim=256,
        n_action_types=6,
        n_variants=3,
        n_tiles=35,
        device="cpu",
        temperature=1.0,
        buffer=None,
        optimizer=None
    ):
        super().__init__()
        self.device = device
        self.temperature = temperature
        self.buffer = buffer or RolloutBuffer()
        self.training_log = {
            "episode": [],
            "loss": [],
            "mean_reward": []
        }

        # === Encoder Modules ===
        self.cnn_enc = MahjongCNNEncoder(out_dim=emb_dim)
        self.mlp_enc = MahjongMLPEncoder(emb_dim=emb_dim)
        fuse_in = emb_dim * 2
        self.fuse = nn.Sequential(
            nn.Linear(fuse_in, 2 * emb_dim),
            nn.ReLU(inplace=True),
            nn.Linear(2 * emb_dim, emb_dim),
            nn.ReLU(inplace=True),
        )

        # === LSTM Backbone ===
        self.lstm = nn.LSTM(
            input_size=emb_dim, hidden_size=lstm_dim, num_layers=1, batch_first=True
        )
        self.h = None

        # === Policy Heads ===
        self.action_type_head = nn.Sequential(
            nn.Linear(lstm_dim, lstm_dim),
            nn.ReLU(inplace=True),
            nn.Linear(lstm_dim, n_action_types),
        )
        self.variant_head = nn.Sequential(
            nn.Linear(lstm_dim, lstm_dim),
            nn.ReLU(inplace=True),
            nn.Linear(lstm_dim, n_variants),
        )
        self.tile_head = nn.Sequential(
            nn.Linear(lstm_dim, lstm_dim),
            nn.ReLU(inplace=True),
            nn.Linear(lstm_dim, n_tiles),
        )

        # === Value Head ===
        self.value = nn.Sequential(
            nn.Linear(lstm_dim, lstm_dim),
            nn.ReLU(inplace=True),
            nn.Linear(lstm_dim, 1),
        )

        self.optimizer = optimizer or torch.optim.Adam(self.parameters(), lr=3e-4)

    # -------------------------------------------------
    # Encode observation
    # -------------------------------------------------
    def encode_state(self, obs):
        """
            z: (B, out_dim=emb_dim)
        """
        obs = self.to_tensor(obs)

        # 回合資訊
        round_info = obs[OBSKey.ROUND_INFO]
        # ----------------------------------------------------
        # 場風     (one hot)
        # 剩餘牌數 (需正規化)
        # ----------------------------------------------------
        round_wind = round_info[OBSKey.ROUND_WIND]
        remain_tiles = round_info[OBSKey.REMAIN_TILES]
        
        # 公開資訊
        public_info = obs[OBSKey.PUBLIC_INFO]
        # ----------------------------------------------------
        # 最後打出的牌
        # 河面     (需正規化)
        # 吃       (需正規化)
        # 碰
        # 槓
        # 暗槓計數 (需正規化)
        # ----------------------------------------------------
        last_played_tile = public_info[OBSKey.LAST_PLAYED_TILE]
        discards = public_info[OBSKey.DISCARDS]
        meld_chi = public_info[OBSKey.MELD_CHI]
        meld_pong = public_info[OBSKey.MELD_PONG]
        meld_kong_exposed = public_info[OBSKey.MELD_KONG_EXPOSED]
        meld_kong_concealed_count = public_info[OBSKey.MELD_KONG_CONCEALED_COUNT]

        # 當前玩家資訊
        player_view = obs[OBSKey.PLAYER_VIEW]
        # ----------------------------------------------------
        # 自風     (one hot)
        # 分數     (需正規化)
        # 自家暗槓
        # 自家手牌 (需正規化)
        # 動作遮罩
        # ----------------------------------------------------
        wind_self = player_view[OBSKey.WIND_SELF]
        score_self = player_view[OBSKey.SCORE_SELF]
        meld_kong_concealed_self = player_view[OBSKey.MELD_KONG_CONCEALED_SELF]
        hand_self = player_view[OBSKey.HAND_SELF]
        action_mask = player_view[OBSKey.ACTION_MASK].bool()

        # 結果資訊
        result = obs[OBSKey.RESULT]
        # ----------------------------------------------------
        # 胡玩家風位 
        # 放槍玩家風位
        # 流局
        # ----------------------------------------------------
        win_flag = result[OBSKey.WIN_FLAG]
        chuck_flag = result[OBSKey.CHUCK_FLAG]
        draw_flag = result[OBSKey.DRAW_FLAG]

        cnn_z = self.cnn_enc(
            discards=discards,
            meld_chi=meld_chi,
            meld_pong=meld_pong,
            meld_kong_exposed=meld_kong_exposed,
            meld_kong_concealed_self=meld_kong_concealed_self,
            hand_self=hand_self,
        )
        mlp_z = self.mlp_enc(
            round_wind=round_wind,
            wind_self=wind_self,
            remain_tiles=remain_tiles,
            meld_kong_concealed_count=meld_kong_concealed_count,
            score_self=score_self,
            win_flag=win_flag,
            chuck_flag=chuck_flag,
            draw_flag=draw_flag,
        )

        z = torch.cat([cnn_z, mlp_z], dim=1)
        z = self.fuse(z)
        return z, action_mask

    # -------------------------------------------------
    # Utility: Convert nested data to tensor
    # -------------------------------------------------
    def to_tensor(self, data):
        if torch.is_tensor(data):
            return data.to(self.device)
        if isinstance(data, np.ndarray):
            return torch.from_numpy(data).to(device=self.device, dtype=torch.float32)
        if isinstance(data, dict):
            return {k: self.to_tensor(v) for k, v in data.items()}
        return data
    
    def add_time(self, x_t):
        if x_t.dim() == 2:
            x_seq = x_t.unsqueeze(1)
        return x_seq
    
    # -------------------------------------------------
    # Forward through LSTM
    # -------------------------------------------------
    def forward(self, obs):
        
        z_t, action_mask = self.encode_state(obs) # z_t: (B, in_dim)
        z_t = self.add_time(z_t)                  # z_t: (B, T, in_dim)

        z_seq, self.h = self.lstm(z_t, self.h)
        pi = (
            self.action_type_head(z_seq),
            self.variant_head(z_seq),
            self.tile_head(z_seq)
        )
        v = self.value(z_seq)
        return pi, v, action_mask

    def reset(self):
        self.h = None
        self.buffer.clear()
        
        self.optimizer.zero_grad(set_to_none=True)
        with torch.no_grad():
            for param in self.parameters():
                param.grad = None

    # -------------------------------------------------
    # Policy: select action
    # -------------------------------------------------
    @torch.no_grad()
    def select_action(self, observation):
        
        (logits_action_type, logits_variant, logits_tile), v_seq, action_mask = self.forward(observation)

        # Layer 1: action_type
        mask_action_type = action_mask.any(dim=(1, 2))
        masked_logits = logits_action_type.clone().squeeze()
        masked_logits[~mask_action_type] = -1e9
        dist = torch.distributions.Categorical(logits=masked_logits / self.temperature)
        action_type = dist.sample()
        logprob_action_type = dist.log_prob(action_type)

        # Layer 2: variant
        mask_variant = action_mask[action_type].any(dim=1)
        masked_logits = logits_variant.clone().squeeze()
        masked_logits[~mask_variant] = -1e9
        dist = torch.distributions.Categorical(logits=masked_logits / self.temperature)
        variant = dist.sample()
        logprob_variant = dist.log_prob(variant)

        # # Layer 3: tile
        mask_tile = action_mask[action_type, variant]
        masked_logits = logits_tile.clone().squeeze()
        masked_logits[~mask_tile] = -1e9
        dist = torch.distributions.Categorical(logits=masked_logits / self.temperature)
        tile = dist.sample()
        logprob_tile = dist.log_prob(tile)

        v = v_seq.squeeze()
        logprob_sum = (logprob_action_type + logprob_variant + logprob_tile).item()

        return (action_type.item(), variant.item(), tile.item()), logprob_sum, v.item()

    # -------------------------------------------------
    # GAE calculation
    # -------------------------------------------------
    def compute_gae(self, rewards, state_values, is_terminals, next_value):
        gae = 0
        returns = []
        for step in reversed(range(len(rewards))):
            delta = rewards[step] + self.GAMMA * (1 - is_terminals[step]) * next_value - state_values[step]
            gae = delta + self.GAMMA * self.LAMBDA * (1 - is_terminals[step]) * gae
            next_value = state_values[step]
            returns.insert(0, gae + state_values[step])
        return torch.tensor(returns, dtype=torch.float32, device=self.device)

    # -------------------------------------------------
    # PPO update (3-layer policy)
    # -------------------------------------------------
    def update(self):
        if len(self.buffer.states) == 0: return

        actions = torch.tensor(self.buffer.actions, device=self.device)
        old_logprobs = torch.tensor(self.buffer.logprobs, device=self.device)
        state_values = torch.tensor(self.buffer.state_values, device=self.device)
        rewards = self.buffer.rewards
        is_terminals = self.buffer.is_terminals

        next_value = state_values[-1]
        returns = self.compute_gae(rewards, state_values, is_terminals, next_value)
        advantages = returns - state_values
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)

        total_loss = 0.0

        for i, state in enumerate(self.buffer.states):
            (logits_action_type, logits_variant, logits_tile), v_seq, action_mask = self.forward(state)

            # === Action type ===
            mask_action_type = action_mask.any(dim=(1, 2))
            masked_logits_action_type = logits_action_type.clone().squeeze()
            masked_logits_action_type[~mask_action_type] = -1e9
            dist_action_type = torch.distributions.Categorical(logits=masked_logits_action_type)
            action_type = actions[i, 0]
            logprob_action_type = dist_action_type.log_prob(action_type)
            entropy_action_type = dist_action_type.entropy().mean()

            # === Variant ===
            mask_variant = action_mask[action_type].any(dim=1)
            masked_logits_variant = logits_variant.clone().squeeze()
            masked_logits_variant[~mask_variant] = -1e9
            dist_variant = torch.distributions.Categorical(logits=masked_logits_variant)
            variant = actions[i, 1]
            logprob_variant = dist_variant.log_prob(variant)
            entropy_variant = dist_variant.entropy().mean()

            # === Tile ===
            mask_tile = action_mask[action_type, variant]
            masked_logits_tile = logits_tile.clone().squeeze()
            masked_logits_tile[~mask_tile] = -1e9
            dist_tile = torch.distributions.Categorical(logits=masked_logits_tile)
            tile = actions[i, 2]
            logprob_tile = dist_tile.log_prob(tile)
            entropy_tile = dist_tile.entropy().mean()

            logprob_total = logprob_action_type + logprob_variant + logprob_tile
            entropy_total = (entropy_action_type + entropy_variant + entropy_tile) / 3.0

            ratio = torch.exp(logprob_total - old_logprobs[i])
            surr1 = ratio * advantages[i]
            surr2 = torch.clamp(ratio, 1 - self.CLIP_EPS, 1 + self.CLIP_EPS) * advantages[i]
            policy_loss = -torch.min(surr1, surr2)
            value_loss = F.mse_loss(v_seq.squeeze(), returns[i])

            loss = policy_loss + self.VALUE_COEF * value_loss - self.ENTROPY_COEF * entropy_total
            total_loss += loss

        total_loss = total_loss / len(self.buffer.states)
        self.optimizer.zero_grad()
        total_loss.backward()
        torch.nn.utils.clip_grad_norm_(self.parameters(), self.MAX_GRAD_NORM)
        self.optimizer.step()

        self.training_log["episode"].append(len(self.training_log["episode"]) + 1)
        self.training_log["loss"].append(total_loss.item())
        self.training_log["mean_reward"].append(np.mean(rewards))

        # 繪圖
        self.plot_training()

        # 保存資料 (loss, mean_reward)
        df = pd.DataFrame(self.training_log)
        df.to_csv("logs/ppo_training_log.csv", index=False)
        
        # 保存模型
        self.save(os.path.join(PPOAgent.directory, PPOAgent.filename))

        self.reset()
        
    
    def save(self, path: str):
        """保存模型權重與 optimizer 狀態"""
        checkpoint = {
            "model_state_dict": self.state_dict(),
            "optimizer_state_dict": self.optimizer.state_dict(),
        }
        torch.save(checkpoint, path)
        print(f"[PPO] 模型已保存至: {path}")

    def load(self, path: str):
        """載入模型權重與 optimizer 狀態"""
        checkpoint = torch.load(path, map_location=self.device)
        self.load_state_dict(checkpoint["model_state_dict"])
        self.optimizer.load_state_dict(checkpoint["optimizer_state_dict"])
        print(f"[PPO] 模型已載入自: {path}")

    def plot_training(self):
        episodes = self.training_log["episode"]
        losses = self.training_log["loss"]
        rewards = self.training_log["mean_reward"]

        plt.figure(figsize=(10,5))
        plt.subplot(1,2,1)
        plt.plot(episodes, losses, label="PPO Loss")
        plt.xlabel("Episode")
        plt.ylabel("Loss")
        plt.title("Training Loss")
        plt.legend()

        plt.subplot(1,2,2)
        plt.plot(episodes, rewards, label="Mean Reward", color='orange')
        plt.xlabel("Episode")
        plt.ylabel("Reward")
        plt.title("Reward Trend")
        plt.legend()

        plt.tight_layout()
        # plt.show()
        plt.savefig(f"logs/PPO_plot_{len(self.training_log['episode'])}.png")



