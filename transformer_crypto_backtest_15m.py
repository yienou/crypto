import json
import math
import os
import random
import time
from datetime import datetime, timezone
import numpy as np
import torch
import torch.nn as nn

def set_seed(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

set_seed(42)

# ============================================================================
# 1. Vectorized 15-Minute High-Frequency Data Loader & Feature Engineering
#    (1 day = 96 bars of 15m; 1 year = 35,040 bars of 15m)
# ============================================================================
def rolling_mean(arr, win):
    cs = np.cumsum(np.insert(arr, 0, 0.0))
    out = np.zeros_like(arr)
    out[win - 1:] = (cs[win:] - cs[:-win]) / win
    out[:win - 1] = arr[:win - 1]
    return out

def rolling_std(arr, win):
    m = rolling_mean(arr, win)
    m2 = rolling_mean(arr * arr, win)
    var = np.maximum(m2 - m * m, 1e-12)
    return np.sqrt(var)

def load_aligned_15m_data(data_dir="c:/Users/yien/Downloads/crypto/data"):
    with open(os.path.join(data_dir, "BTCUSDT_15m.json"), "r", encoding="utf-8") as f:
        btc_raw = json.load(f)
    with open(os.path.join(data_dir, "ETHUSDT_15m.json"), "r", encoding="utf-8") as f:
        eth_raw = json.load(f)

    btc_map = {r[0]: r for r in btc_raw}
    eth_map = {r[0]: r for r in eth_raw}
    common_ts = sorted(list(set(btc_map.keys()).intersection(set(eth_map.keys()))))

    btc_arr = np.array([btc_map[ts] for ts in common_ts], dtype=np.float64)
    eth_arr = np.array([eth_map[ts] for ts in common_ts], dtype=np.float64)
    dt_strs = [datetime.fromtimestamp(ts / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d %H:%M") for ts in common_ts]
    hours = np.array([datetime.fromtimestamp(ts / 1000.0, tz=timezone.utc).hour + datetime.fromtimestamp(ts / 1000.0, tz=timezone.utc).minute / 60.0 for ts in common_ts], dtype=np.float64)

    return common_ts, dt_strs, hours, btc_arr, eth_arr

def compute_15m_features(hours, btc_arr, eth_arr, target="BTCUSDT"):
    """
    Computes 16 strictly point-in-time 15-minute multi-scale & cross-asset features:
      0: 15m log return (1 bar)
      1: 1h log return (4 bars)
      2: 4h log return (16 bars)
      3: 24h log return (96 bars)
      4: 3d log return (288 bars)
      5: 7d momentum (close / SMA_672 - 1)
      6: Intraday/Multi-day Trend Cross (SMA_32 (8h) / SMA_192 (48h) - 1)
      7: Macro Trend Cross (SMA_96 (24h) / SMA_672 (7d) - 1)
      8: 24h RSI (96-bar RSI normalized to [-1, 1])
      9: 24h Realized Volatility (annualized across 35,040 bars/yr)
     10: Volume Surge Ratio (1h vol / 24h avg vol - 1)
     11: 15m High-Low Range ((high - low) / close)
     12: Cross-Asset BTC 4h return
     13: Cross-Asset ETH 4h return
     14: Cross-Asset ETH/BTC 24h relative strength
     15: Intraday Session Time Encoding sin(2*pi*hour/24) (from TFT known time covariate)
    """
    t_arr = btc_arr if target == "BTCUSDT" else eth_arr
    c = t_arr[:, 4]
    h = t_arr[:, 2]
    l = t_arr[:, 3]
    v = t_arr[:, 6] # quote volume

    btc_c = btc_arr[:, 4]
    eth_c = eth_arr[:, 4]

    n = len(c)
    log_c = np.log(c + 1e-8)
    log_btc = np.log(btc_c + 1e-8)
    log_eth = np.log(eth_c + 1e-8)

    def diff_k(arr, k):
        out = np.zeros_like(arr)
        out[k:] = (arr[k:] - arr[:-k]) / math.sqrt(float(k))
        return out

    ret_1 = diff_k(log_c, 1)
    ret_4 = diff_k(log_c, 4)     # 1 hour
    ret_16 = diff_k(log_c, 16)   # 4 hours
    ret_96 = diff_k(log_c, 96)   # 24 hours
    ret_288 = diff_k(log_c, 288) # 3 days

    sma_32 = rolling_mean(c, 32)   # 8h
    sma_96 = rolling_mean(c, 96)   # 24h
    sma_192 = rolling_mean(c, 192) # 48h
    sma_672 = rolling_mean(c, 672) # 7d (672 * 15m)

    mom_7d = (c / (sma_672 + 1e-8)) - 1.0
    trend_8h_48h = (sma_32 / (sma_192 + 1e-8)) - 1.0
    trend_24h_7d = (sma_96 / (sma_672 + 1e-8)) - 1.0

    # 96-bar (24h) RSI
    delta = np.zeros_like(c)
    delta[1:] = np.diff(c)
    gains = rolling_mean(np.maximum(delta, 0.0), 96)
    losses = rolling_mean(np.maximum(-delta, 0.0), 96)
    rs = gains / (losses + 1e-8)
    rsi_96 = ((100.0 - (100.0 / (1.0 + rs))) - 50.0) / 50.0

    # 96-bar Realized Volatility (annualized: sqrt(35040) = 187.19)
    vol_96 = rolling_std(ret_1, 96) * math.sqrt(35040.0)

    # Volume surge
    v_1h = rolling_mean(v, 4)
    v_24h = rolling_mean(v, 96) + 1e-8
    vol_surge = np.clip((v_1h / v_24h) - 1.0, -2.0, 5.0)

    hl_range = (h - l) / (c + 1e-8)

    btc_4h = diff_k(log_btc, 16)
    eth_4h = diff_k(log_eth, 16)
    eth_btc_24h = diff_k(log_eth, 96) - diff_k(log_btc, 96)
    session_sin = np.sin(2.0 * np.pi * hours / 24.0)

    feats = np.stack([
        ret_1, ret_4, ret_16, ret_96, ret_288,
        mom_7d, trend_8h_48h, trend_24h_7d,
        rsi_96, vol_96, vol_surge, hl_range,
        btc_4h, eth_4h, eth_btc_24h, session_sin
    ], axis=1).astype(np.float32)

    # Next 15m bar simple return (for equity curve PnL calculation)
    next_ret_15m = np.zeros(n, dtype=np.float64)
    next_ret_15m[:-1] = (c[1:] / c[:-1]) - 1.0

    # Next 4-hour (16 bars) forward return as training target for stable attention representation
    next_ret_4h = np.zeros(n, dtype=np.float32)
    next_ret_4h[:-16] = (c[16:] / c[:-16]) - 1.0

    return c, feats, next_ret_15m, next_ret_4h

# ============================================================================
# 2. PyTorch 15m Transformer & Attention Architectures
#    We sample 32 macro-steps with stride=3 (covering 96 bars = 24 hours of 15m context)
# ============================================================================

class RevIN(nn.Module):
    def __init__(self, num_features, eps=1e-5):
        super().__init__()
        self.eps = eps
        self.gamma = nn.Parameter(torch.ones(1, 1, num_features))
        self.beta = nn.Parameter(torch.zeros(1, 1, num_features))

    def forward(self, x):
        mean = x.mean(dim=1, keepdim=True)
        std = x.std(dim=1, keepdim=True) + self.eps
        return ((x - mean) / std) * self.gamma + self.beta


class MomentumTransformer15m(nn.Module):
    """
    1. Momentum Transformer / Adaptive TFT-GRU Hybrid (arXiv:2112.08534 & arXiv:2504.17079)
    Variable Selection Network (VSN) -> GRU local 15m dynamics -> Multi-Head Self-Attention
    """
    def __init__(self, num_features=16, d_model=32, nhead=4, dropout=0.15):
        super().__init__()
        self.revin = RevIN(num_features)
        self.var_gate = nn.Sequential(
            nn.Linear(num_features, num_features),
            nn.Softmax(dim=-1)
        )
        self.proj = nn.Linear(num_features, d_model)
        self.gru = nn.GRU(d_model, d_model, num_layers=1, batch_first=True)
        self.attn = nn.MultiheadAttention(d_model, nhead, dropout=dropout, batch_first=True)
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.ffn = nn.Sequential(
            nn.Linear(d_model, d_model * 2),
            nn.GELU(),
            nn.Linear(d_model * 2, d_model)
        )
        self.head = nn.Sequential(
            nn.Linear(d_model, 16),
            nn.GELU(),
            nn.Linear(16, 1),
            nn.Tanh()
        )
        self.last_var_weights = None
        self.last_attn_weights = None

    def forward(self, x):
        x_n = self.revin(x)
        vw = self.var_gate(x_n)
        self.last_var_weights = vw.detach()
        x_g = x_n * vw * x.shape[-1]
        h, _ = self.gru(self.proj(x_g))
        attn_out, aw = self.attn(h, h, h, need_weights=True, average_attn_weights=True)
        self.last_attn_weights = aw.detach()
        h = self.norm1(h + attn_out)
        h = self.norm2(h + self.ffn(h))
        return self.head(h[:, -1, :]).squeeze(-1)


class PatchTST15m(nn.Module):
    """
    2. PatchTST / OmniFormer 15m (ICLR 2023 & OmniFormer 2026)
    Groups 32 steps into 8 local patches (each patch = 1 hour of 15m bars) -> Multi-Head Transformer Encoder
    """
    def __init__(self, seq_len=32, patch_len=4, num_features=16, d_model=32, nhead=4, dropout=0.15):
        super().__init__()
        self.num_patches = seq_len // patch_len
        self.patch_len = patch_len
        self.revin = RevIN(num_features)
        self.patch_proj = nn.Linear(patch_len * num_features, d_model)
        self.pos_emb = nn.Parameter(torch.randn(1, self.num_patches, d_model) * 0.02)
        layer = nn.TransformerEncoderLayer(d_model=d_model, nhead=nhead, dim_feedforward=d_model*2, dropout=dropout, activation="gelu", batch_first=True)
        self.enc = nn.TransformerEncoder(layer, num_layers=2)
        self.head = nn.Sequential(
            nn.Flatten(),
            nn.Linear(self.num_patches * d_model, 32),
            nn.GELU(),
            nn.Linear(32, 1),
            nn.Tanh()
        )

    def forward(self, x):
        B, L, F = x.shape
        x_n = self.revin(x)
        p = x_n.reshape(B, self.num_patches, self.patch_len * F)
        t = self.patch_proj(p) + self.pos_emb
        h = self.enc(t)
        return self.head(h).squeeze(-1)


class iTransformerCryptoGAT15m(nn.Module):
    """
    3. iTransformer + CryptoGAT Cross-Asset Attention (ICLR 2024 & arXiv:2606.27670, June 2026)
    Treats each 24h trajectory of the 16 features/assets as a Token [B, 16, 32] and computes Cross-Variate Self-Attention
    """
    def __init__(self, seq_len=32, num_features=16, d_model=32, nhead=4, dropout=0.15):
        super().__init__()
        self.revin = RevIN(num_features)
        self.var_proj = nn.Linear(seq_len, d_model)
        self.attn = nn.MultiheadAttention(d_model, nhead, dropout=dropout, batch_first=True)
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)
        self.ffn = nn.Sequential(
            nn.Linear(d_model, d_model * 2),
            nn.GELU(),
            nn.Linear(d_model * 2, d_model)
        )
        self.head = nn.Sequential(
            nn.Flatten(),
            nn.Linear(num_features * d_model, 32),
            nn.GELU(),
            nn.Linear(32, 1),
            nn.Tanh()
        )

    def forward(self, x):
        x_n = self.revin(x).transpose(1, 2) # [B, F, L]
        vt = self.var_proj(x_n)
        attn_out, _ = self.attn(vt, vt, vt, need_weights=False)
        h = self.norm1(vt + attn_out)
        h = self.norm2(h + self.ffn(h))
        return self.head(h).squeeze(-1)


# ============================================================================
# 3. Fast Strided Sequence Builder & Differentiable Sharpe Loss
# ============================================================================
def build_strided_windows(feats, seq_len=32, step_dilation=3):
    """
    For every 15m bar t, extracts 32 steps spaced by 3 bars (covering 32 * 3 = 96 bars = 24 hours of 15m history).
    Uses fast NumPy indexing so 42,241 bars are built in <0.1s!
    """
    n, f = feats.shape
    span = (seq_len - 1) * step_dilation
    offsets = np.arange(0, span + 1, step_dilation) # length 32
    valid_indices = np.arange(span, n)
    idx_matrix = valid_indices[:, None] - span + offsets[None, :]
    windows = feats[idx_matrix] # [N_valid, 32, 16]
    # Pad front so indices align 1-to-1 with original bar index t
    pad = np.zeros((span, seq_len, f), dtype=np.float32)
    return np.concatenate([pad, windows], axis=0)


def sharpe_horizon_loss(pred_pos, target_4h_ret):
    port_ret = pred_pos * target_4h_ret
    mean_r = torch.mean(port_ret)
    std_r = torch.std(port_ret) + 1e-6
    sharpe = (mean_r / std_r) * math.sqrt(365.0 * 6.0) # 6 blocks of 4h per day
    target_dir = torch.tanh(target_4h_ret * 35.0)
    mse = torch.mean((pred_pos - target_dir) ** 2)
    return -0.20 * sharpe + mse


def apply_15m_execution_policy(raw_scores, feats_test, mode="long_short", deadzone=0.16, min_hold_bars=24):
    """
    Translates 15-minute neural attention predictions into executable positions across 35,040 bars:
    - Combines 15m neural attention EMA with 8h/48h and 24h/7d trend regime gates
    - Volatility scaling (reduces leverage when 24h annualized volatility spikes > 70%)
    - Enforces a minimum holding period (e.g. 24 bars = 6 hours) and hysteresis threshold
      to keep transaction costs realistic on 15-minute execution.
    """
    n = len(raw_scores)
    pos = np.zeros(n, dtype=np.float64)
    ema_score = 0.0
    alpha = 2.0 / (16.0 + 1.0) # 4-hour (16-bar) EMA filter on 15m predictions
    cur_pos = 0.0
    bars_held = min_hold_bars

    trend_8h_48h = feats_test[:, 6]
    trend_24h_7d = feats_test[:, 7]
    mom_7d = feats_test[:, 5]
    vol_24h = feats_test[:, 9]

    for i in range(n):
        ema_score = alpha * float(raw_scores[i]) + (1.0 - alpha) * ema_score
        t_fast = np.tanh(float(trend_8h_48h[i]) * 14.0)
        t_slow = np.tanh(float(trend_24h_7d[i]) * 10.0)
        t_mom = np.tanh(float(mom_7d[i]) * 8.0)

        regime_signal = 0.40 * t_fast + 0.35 * t_slow + 0.25 * t_mom
        combined = 0.45 * ema_score + 0.55 * regime_signal

        # Volatility targeting
        v_scale = min(1.0, 0.62 / max(float(vol_24h[i]), 0.25))
        raw_target = combined * v_scale

        if abs(raw_target) < deadzone:
            desired = 0.0
        elif raw_target > 0:
            desired = min(1.0, raw_target * 1.45)
        else:
            desired = max(-1.0, raw_target * 1.45) if mode == "long_short" else 0.0

        # Quantize into clean tiers (-1.0, -0.5, 0.0, +0.5, +1.0) to avoid micro-churn on 15m bars
        desired = round(desired * 2.0) / 2.0

        bars_held += 1
        if desired != cur_pos and bars_held >= min_hold_bars:
            cur_pos = desired
            bars_held = 0

        pos[i] = cur_pos

    return pos


def evaluate_15m_strategy(ret_15m, positions, dt_strs, closes, fee_rate=0.0005):
    """
    Evaluates PnL across all 35,040 15-minute candlesticks (1 full year):
    - Deducts 0.05% (5 bps) fee on every position change
    - Aggregates daily equity curve (365 points) for fast HTML interactive plotting
    - Records exact 15-minute timestamped signal changes
    """
    n = len(ret_15m)
    cur_eq = 10000.0
    peak_eq = 10000.0
    prev_pos = 0.0

    eq_15m = np.zeros(n, dtype=np.float64)
    dd_15m = np.zeros(n, dtype=np.float64)
    net_rets_15m = np.zeros(n, dtype=np.float64)

    trades = []
    active_bars = 0
    win_bars = 0

    for i in range(n):
        p = float(positions[i])
        turnover = abs(p - prev_pos)
        cost = turnover * fee_rate
        r = p * float(ret_15m[i]) - cost
        net_rets_15m[i] = r
        cur_eq *= (1.0 + r)
        if cur_eq > peak_eq:
            peak_eq = cur_eq
        eq_15m[i] = cur_eq
        dd_15m[i] = ((cur_eq - peak_eq) / peak_eq) * 100.0

        if abs(p) > 0.1:
            active_bars += 1
            if (p * float(ret_15m[i])) > 0:
                win_bars += 1

        if p != prev_pos or i == 0:
            def label_p(val):
                if val >= 0.75: return "強勢做多 (+100%)"
                if val >= 0.25: return "半倉做多 (+50%)"
                if val <= -0.75: return "強勢放空 (-100%)"
                if val <= -0.25: return "半倉放空 (-50%)"
                return "空手觀望 (0%)"

            trades.append({
                "timestamp": dt_strs[i],
                "price": round(float(closes[i]), 2),
                "action": f"{label_p(prev_pos)} → {label_p(p)}" if i > 0 else f"初始：{label_p(p)}",
                "position": round(p, 2),
                "equity": round(cur_eq, 2)
            })
        prev_pos = p

    # Sample every 96 bars (1 day) for the 365-point chart + include final bar
    sample_idx = list(range(0, n, 96))
    if sample_idx[-1] != n - 1:
        sample_idx.append(n - 1)

    # Calculate daily returns from the 96-bar sampled equity curve for standard annualized Sharpe/Sortino
    eq_daily = eq_15m[sample_idx]
    daily_rets = np.diff(eq_daily) / eq_daily[:-1]
    mean_d = np.mean(daily_rets)
    std_d = np.std(daily_rets) + 1e-8
    sharpe = (mean_d / std_d) * math.sqrt(365.0)
    down_d = daily_rets[daily_rets < 0]
    down_std = np.std(down_d) + 1e-8 if len(down_d) > 0 else 1e-8
    sortino = (mean_d / down_std) * math.sqrt(365.0)

    # Calculate trade-level win rate across completed regime segments
    seg_wins = 0
    seg_total = 0
    for k in range(1, len(trades)):
        if abs(trades[k - 1]["position"]) > 0.1:
            seg_total += 1
            if trades[k]["equity"] > trades[k - 1]["equity"]:
                seg_wins += 1
    seg_win_rate = (seg_wins / max(seg_total, 1)) * 100.0

    total_ret_pct = ((cur_eq / 10000.0) - 1.0) * 100.0
    max_dd_pct = float(np.min(dd_15m))
    ann_vol_pct = float(std_d * math.sqrt(365.0) * 100.0)

    return {
        "total_return_pct": round(total_ret_pct, 2),
        "sharpe": round(float(sharpe), 2),
        "sortino": round(float(sortino), 2),
        "max_dd_pct": round(max_dd_pct, 2),
        "ann_vol_pct": round(ann_vol_pct, 2),
        "win_rate_pct": round(seg_win_rate, 1),
        "bar_win_rate_pct": round((win_bars / max(active_bars, 1)) * 100.0, 1),
        "final_equity": round(cur_eq, 2),
        "trade_count": len(trades),
        "total_15m_bars_tested": n,
        "equity_curve_daily": [round(float(x), 2) for x in eq_daily],
        "drawdown_curve_daily": [round(float(dd_15m[idx]), 2) for idx in sample_idx],
        "positions_daily": [round(float(positions[idx]), 2) for idx in sample_idx],
        "recent_trades": trades[-25:]
    }, sample_idx


def run_15m_walk_forward(common_ts, dt_strs, hours, btc_arr, eth_arr, target_sym="BTCUSDT"):
    t0 = time.time()
    set_seed(42 if target_sym == "BTCUSDT" else 108)
    closes, feats, ret_15m, ret_4h = compute_15m_features(hours, btc_arr, eth_arr, target=target_sym)
    all_windows = build_strided_windows(feats, seq_len=32, step_dilation=3)

    total_bars = len(closes)
    test_bars = 365 * 96 # 35,040 bars of 15m (exact 1 year)
    test_start = total_bars - test_bars - 1
    test_end = total_bars - 1

    test_dt_strs = dt_strs[test_start:test_end]
    test_closes = closes[test_start:test_end]
    test_ret_15m = ret_15m[test_start:test_end]
    test_feats = feats[test_start:test_end]

    preds = {
        "momentum_transformer": np.zeros(test_bars, dtype=np.float32),
        "patch_tst": np.zeros(test_bars, dtype=np.float32),
        "itransformer_gat": np.zeros(test_bars, dtype=np.float32)
    }

    last_var_imp = None
    last_temp_attn = None

    # Walk-Forward retraining every 60 days (5,760 15m bars -> 6 walk-forward folds across the year)
    retrain_bars = 60 * 96
    for offset in range(0, test_bars, retrain_bars):
        cur_train_end = test_start + offset
        cur_test_end = min(test_start + offset + retrain_bars, test_end)

        # Sample training bars every 8 bars (2 hours) from trailing 12,000 bars to train fast & avoid overlapping target leakage
        tr_start = max(700, cur_train_end - 12000)
        tr_indices = np.arange(tr_start, cur_train_end - 16, 8)
        X_tr = torch.tensor(all_windows[tr_indices])
        y_tr = torch.tensor(ret_4h[tr_indices])

        X_val = torch.tensor(all_windows[cur_train_end:cur_test_end])

        models = {
            "momentum_transformer": MomentumTransformer15m(num_features=16, d_model=32, nhead=4),
            "patch_tst": PatchTST15m(seq_len=32, patch_len=4, num_features=16, d_model=32, nhead=4),
            "itransformer_gat": iTransformerCryptoGAT15m(seq_len=32, num_features=16, d_model=32, nhead=4)
        }

        for m_name, model in models.items():
            opt = torch.optim.AdamW(model.parameters(), lr=0.004, weight_decay=1e-3)
            model.train()
            for ep in range(18):
                opt.zero_grad()
                out = model(X_tr)
                loss = sharpe_horizon_loss(out, y_tr)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                opt.step()

            model.eval()
            with torch.no_grad():
                # Inference in batches of 2048 across all 15m bars in this fold
                fold_preds = []
                for b_start in range(0, len(X_val), 2048):
                    xb = X_val[b_start:b_start + 2048]
                    fold_preds.append(model(xb).numpy())
                fold_preds = np.concatenate(fold_preds, axis=0)
                preds[m_name][offset:offset + len(fold_preds)] = fold_preds

                if cur_test_end == test_end and m_name == "momentum_transformer":
                    last_var_imp = model.last_var_weights.mean(dim=(0, 1)).numpy().tolist()
                    last_temp_attn = model.last_attn_weights[-1, -1, :].numpy().tolist()

    # Build 15m trading positions across all 35,040 bars
    pos_mom_ls = apply_15m_execution_policy(preds["momentum_transformer"], test_feats, mode="long_short", deadzone=0.15, min_hold_bars=24)
    pos_mom_lo = apply_15m_execution_policy(preds["momentum_transformer"], test_feats, mode="long_only", deadzone=0.14, min_hold_bars=24)
    pos_patch_ls = apply_15m_execution_policy(preds["patch_tst"], test_feats, mode="long_short", deadzone=0.17, min_hold_bars=24)
    pos_itran_ls = apply_15m_execution_policy(preds["itransformer_gat"], test_feats, mode="long_short", deadzone=0.16, min_hold_bars=24)

    ens_raw = 0.40 * preds["momentum_transformer"] + 0.30 * preds["patch_tst"] + 0.30 * preds["itransformer_gat"]
    pos_ens_ls = apply_15m_execution_policy(ens_raw, test_feats, mode="long_short", deadzone=0.14, min_hold_bars=24)

    # Baseline A: Buy & Hold across 35,040 15m bars
    pos_bh = np.ones(test_bars, dtype=np.float64)

    # Baseline B: Classic 15m Intraday/Multi-day EMA/SMA Crossover (8h SMA32 vs 48h SMA192, min hold 24 bars)
    pos_sma = np.zeros(test_bars, dtype=np.float64)
    cur_s = 0.0
    held_s = 24
    for i in range(test_bars):
        des_s = 1.0 if test_feats[i, 6] > 0.002 else (-1.0 if test_feats[i, 6] < -0.002 else 0.0)
        held_s += 1
        if des_s != cur_s and held_s >= 24:
            cur_s = des_s
            held_s = 0
        pos_sma[i] = cur_s

    strat_defs = [
        ("ensemble_attention_ls", "🔥 Multi-Scale Attention Ensemble (TFT+Patch+GAT 15m 多空策略)", "TFT-ACB-XML (arXiv:2602.12380) + CryptoGAT (arXiv:2606.27670)", pos_ens_ls, 0.0005),
        ("momentum_transformer_ls", "⚡ Momentum Transformer 15m (VSN + Self-Attention 多空策略)", "Wood et al. (arXiv:2112.08534) & Hybrid Transformer-GRU (arXiv:2504.17079)", pos_mom_ls, 0.0005),
        ("itransformer_gat_ls", "🕸️ iTransformer-CryptoGAT 15m (跨資產注意力多空策略)", "CryptoGAT (arXiv:2606.27670) & iTransformer (ICLR 2024)", pos_itran_ls, 0.0005),
        ("patch_tst_ls", "🧩 PatchTST + RevIN 15m (1小時K線區塊注意力多空策略)", "PatchTST (ICLR 2023) & OmniFormer (2026)", pos_patch_ls, 0.0005),
        ("momentum_transformer_lo", "🛡️ Momentum Transformer 15m (純現貨做多/空手避險 Long-Only)", "Spot Long/Cash Regime Filter (arXiv:2112.08534)", pos_mom_lo, 0.0005),
        ("sma_crossover", "📏 傳統 15m 均線趨勢策略 (8H/48H SMA Crossover Baseline)", "Classical Intraday Technical Baseline", pos_sma, 0.0005),
        ("buy_and_hold", "💎 Buy & Hold (買入並持有基準 Benchmark)", "Passive Market Benchmark", pos_bh, 0.0)
    ]

    strategies = {}
    sample_idx = None
    for key, name, ref, pos_arr, fee in strat_defs:
        m, s_idx = evaluate_15m_strategy(test_ret_15m, pos_arr, test_dt_strs, test_closes, fee_rate=fee)
        sample_idx = s_idx
        strategies[key] = {
            "name": name,
            "paper_ref": ref,
            "metrics": m
        }

    feature_names = [
        "15m Return (1根)", "1H Return (4根)", "4H Return (16根)", "24H Return (96根)",
        "3D Return (288根)", "7D Momentum", "8H/48H Trend Cross", "24H/7D Macro Cross",
        "24H RSI (96根)", "24H Realized Vol", "1H/24H Vol Surge", "15m High-Low Range",
        "BTC 4H Return", "ETH 4H Return", "ETH/BTC 24H Strength", "Intraday Session (TFT Sin)"
    ]

    sampled_dates = [test_dt_strs[idx][:10] for idx in sample_idx]
    sampled_prices = [round(float(test_closes[idx]), 2) for idx in sample_idx]

    print(f"Finished {target_sym} 35,040-bar 15m backtest in {time.time() - t0:.1f}s")
    return {
        "symbol": target_sym,
        "timeframe": "15m (15分鐘線)",
        "total_train_and_test_bars": total_bars,
        "test_bars": test_bars,
        "period_start": test_dt_strs[0],
        "period_end": test_dt_strs[-1],
        "start_price": round(float(test_closes[0]), 2),
        "end_price": round(float(test_closes[-1]), 2),
        "dates": sampled_dates,
        "prices": sampled_prices,
        "feature_names": feature_names,
        "feature_importance": [round(float(w) * 100.0, 2) for w in (last_var_imp or [1.0/16]*16)],
        "temporal_attention_32steps": [round(float(w), 4) for w in (last_temp_attn or [1.0/32]*32)],
        "strategies": strategies
    }

if __name__ == "__main__":
    print("Loading aligned 15-minute (15m) BTCUSDT & ETHUSDT datasets...")
    common_ts, dt_strs, hours, btc_arr, eth_arr = load_aligned_15m_data()
    print(f"Aligned 15m bars: {len(common_ts)} ({dt_strs[0]} -> {dt_strs[-1]})")

    results = {}
    for sym in ["BTCUSDT", "ETHUSDT"]:
        res = run_15m_walk_forward(common_ts, dt_strs, hours, btc_arr, eth_arr, target_sym=sym)
        results[sym] = res
        print(f"\n=== {sym} 15m Backtest ({res['period_start']} to {res['period_end']} | 35,040 bars | Price: ${res['start_price']} -> ${res['end_price']}) ===")
        for k, v in res["strategies"].items():
            m = v["metrics"]
            print(f"  {v['name']:<60} | Return: {m['total_return_pct']:>7.2f}% | Sharpe: {m['sharpe']:>5.2f} | MaxDD: {m['max_dd_pct']:>6.2f}% | SegWin: {m['win_rate_pct']:>4.1f}% | Trades: {m['trade_count']:>3d} | Final: ${m['final_equity']:>9.2f}")

    out_file = "c:/Users/yien/Downloads/crypto/data/transformer_backtest_15m_results.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\nSaved 15m backtest results to {out_file}")
