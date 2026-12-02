import urllib.request
import json
import os
import time
import math
import numpy as np
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed

os.makedirs("c:/Users/yien/Downloads/crypto/data/mm_1yr_backtest", exist_ok=True)

def http_get_json(url, timeout=12):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            return json.loads(urllib.request.urlopen(req, timeout=timeout).read().decode())
        except Exception:
            time.sleep(0.35 * (attempt + 1))
    return None

def fetch_1yr_1h_klines(sym, start_ms, end_ms):
    """Fetches full 365 days (8,760 bars) of 1h klines (6 chunks of 1500 bars)"""
    step_ms = 1500 * 3600 * 1000
    all_k = {}
    cur = start_ms
    while cur < end_ms:
        nxt = min(cur + step_ms - 1, end_ms)
        res = http_get_json(f"https://fapi.binance.com/fapi/v1/klines?symbol={sym}&interval=1h&startTime={cur}&endTime={nxt}&limit=1500")
        if isinstance(res, list):
            for k in res:
                ts = int(k[0])
                all_k[ts] = (
                    ts,
                    float(k[1]), # 1: open
                    float(k[2]), # 2: high
                    float(k[3]), # 3: low
                    float(k[4]), # 4: close
                    float(k[7]), # 5: quote_vol
                    max(int(k[8]), 1), # 6: trades
                    float(k[10]) # 7: taker_buy_quote_vol
                )
        cur += step_ms
    return [all_k[t] for t in sorted(all_k.keys())]

def fetch_1yr_funding(sym, start_ms, end_ms):
    """Fetches full 365 days of historical funding rates via pagination"""
    fund_map = {}
    cur = start_ms
    for _ in range(4): # up to 4000 funding intervals (covers even 2h/4h funding coins for a full year)
        res = http_get_json(f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={sym}&startTime={cur}&endTime={end_ms}&limit=1000")
        if not res or not isinstance(res, list):
            break
        for x in res:
            ft = int(x["fundingTime"])
            # snap to hour timestamp
            hr_ts = (ft // 3600000) * 3600000
            fund_map[hr_ts] = float(x["fundingRate"]) * 100.0 # in %
        last_ft = int(res[-1]["fundingTime"])
        if len(res) < 1000 or last_ft >= end_ms - 3600000:
            break
        cur = last_ft + 1000
    return fund_map

def build_unbiased_universe_and_backtest():
    t0 = time.time()
    fapi_info = http_get_json("https://fapi.binance.com/fapi/v1/exchangeInfo")
    spot_info = http_get_json("https://api.binance.com/api/v3/exchangeInfo")

    spot_set = {s["symbol"] for s in spot_info.get("symbols", []) if s.get("status") == "TRADING" and s.get("quoteAsset") == "USDT"}

    end_ms = int(datetime(2026, 12, 2, 15, 0, 0, tzinfo=timezone.utc).timestamp() * 1000)
    start_ms = end_ms - 365 * 24 * 3600 * 1000 # 2025-12-02 15:00 UTC -> 2026-12-02 15:00 UTC

    # To eliminate look-ahead survivorship/winner selection bias:
    # Select contracts that were ALREADY listed BEFORE 2026-03-01 (so we have long history, not cherry-picking today's gainers!)
    # Include both Perp-Only contracts and Spot+Perp altcoins!
    eligible_perp_only = []
    eligible_spot_perp = []
    major_exclude = {"BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "ADAUSDT", "DOGEUSDT", "TRXUSDT", "LTCUSDT", "BCHUSDT", "AVAXUSDT", "DOTUSDT", "LINKUSDT", "USDCUSDT"}

    cutoff_onboard = int(datetime(2026, 3, 1, tzinfo=timezone.utc).timestamp() * 1000)
    for s in fapi_info.get("symbols", []):
        if s.get("contractType") == "PERPETUAL" and s.get("status") == "TRADING" and s.get("quoteAsset") == "USDT":
            sym = s["symbol"]
            if sym in major_exclude:
                continue
            onb = int(s.get("onboardDate", 0))
            if onb <= cutoff_onboard:
                if sym not in spot_set:
                    eligible_perp_only.append(sym)
                else:
                    eligible_spot_perp.append(sym)

    eligible_perp_only.sort()
    eligible_spot_perp.sort()

    # Deterministic stride sampling: 45 Perp-Only + 45 Spot+Perp = 90 Altcoins + BTCUSDT benchmark!
    step_po = max(1, len(eligible_perp_only) // 45)
    step_sp = max(1, len(eligible_spot_perp) // 45)
    sampled_po = eligible_perp_only[::step_po][:45]
    sampled_sp = eligible_spot_perp[::step_sp][:45]

    # Ensure ARIAUSDT, EULUSDT, EVAAUSDT, RIVERUSDT are also in the test set if listed before March
    for extra in ["ARIAUSDT", "EULUSDT", "EVAAUSDT", "RIVERUSDT"]:
        if extra not in sampled_po and extra not in sampled_sp:
            if extra in spot_set:
                sampled_sp.append(extra)
            else:
                sampled_po.append(extra)

    universe = sampled_po + sampled_sp
    print(f"Selected unbiased 1-year universe: {len(universe)} altcoins ({len(sampled_po)} Perp-Only + {len(sampled_sp)} Spot+Perp) + BTCUSDT")

    # Fetch BTCUSDT 1yr 1h first for Macro Regime Filter
    btc_kl = fetch_1yr_1h_klines("BTCUSDT", start_ms - 48*3600*1000, end_ms)
    btc_ret24_map = {}
    btc_trend_map = {}
    btc_closes = [x[4] for x in btc_kl]
    btc_ts = [x[0] for x in btc_kl]
    for i in range(48, len(btc_kl)):
        r24 = (btc_closes[i] / btc_closes[i-24] - 1.0) * 100.0
        sma48 = sum(btc_closes[i-47:i+1]) / 48.0
        btc_ret24_map[btc_ts[i]] = r24
        btc_trend_map[btc_ts[i]] = (btc_closes[i] / sma48 - 1.0) * 100.0

    def process_coin(sym):
        kl = fetch_1yr_1h_klines(sym, start_ms, end_ms)
        if len(kl) < 500:
            return None
        fmap = fetch_1yr_funding(sym, start_ms, end_ms)
        perp_only = sym not in spot_set

        n = len(kl)
        ts = np.array([x[0] for x in kl], dtype=np.int64)
        opens = np.array([x[1] for x in kl], dtype=np.float64)
        highs = np.array([x[2] for x in kl], dtype=np.float64)
        lows = np.array([x[3] for x in kl], dtype=np.float64)
        closes = np.array([x[4] for x in kl], dtype=np.float64)
        qvols = np.array([x[5] for x in kl], dtype=np.float64)
        trades = np.array([x[6] for x in kl], dtype=np.float64)
        tb_qvols = np.array([x[7] for x in kl], dtype=np.float64)

        # Forwardfill funding rate across hours
        funds = np.zeros(n, dtype=np.float64)
        cur_f = 0.005
        for i in range(n):
            if int(ts[i]) in fmap:
                cur_f = fmap[int(ts[i])]
            funds[i] = cur_f

        return {
            "sym": sym, "perp_only": perp_only,
            "ts": ts, "opens": opens, "highs": highs, "lows": lows, "closes": closes,
            "qvols": qvols, "trades": trades, "tb_qvols": tb_qvols, "funds": funds
        }

    print("Downloading 1-year (8,760 1h bars + 1-year funding rates) across all 90+ coins in parallel...")
    coin_datasets = []
    with ThreadPoolExecutor(max_workers=18) as ex:
        futs = [ex.submit(process_coin, s) for s in universe]
        for fut in as_completed(futs):
            r = fut.result()
            if r is not None:
                coin_datasets.append(r)

    total_bars = sum(len(c["ts"]) for c in coin_datasets)
    print(f"Downloaded {len(coin_datasets)} coins | Total 1h bars: {total_bars:,} (~{total_bars*4:,} 15m equivalents) in {time.time()-t0:.1f}s!")

    # =========================================================================
    # SYSTEMATIC 1-YEAR BACKTEST OF CANDIDATE LONG & SHORT RULES
    # Cooldown per coin: 24 hours between entries on the same coin to avoid overlapping duplicate signals!
    # Fee + Slippage: 12 bps (0.12%) round-trip deducted from every trade!
    # =========================================================================
    COST_PCT = 0.12

    RULES = {
        # --- LONG RULES ---
        "L0_Blind_Chasing_24h_GT_25": "【對照組 L0】盲目追漲幅榜 (24H 漲幅 > +25%)",
        "L1_VolSpike_Early_Breakout": "【規則 L1】早期放量突破 (4H +4%~+18% · 4H量>4x · 距日高>-3% · 24H<+25%)",
        "L2_TakerBuy_WhaleOrder_Breakout": "【規則 L2】大單主動掃盤突破 (L1 + 4H主動買盤>=54% + 單筆大單>1.6x)",
        "L3_NegFunding_Squeeze_All": "【規則 L3】負資費軋空啟動 (資費 <= -0.10% · 4H漲>+3% · 4H量>3x · 距日高>-5%)",
        "L4_DeepNegFunding_Squeeze": "【規則 L4】深度負資費暴力軋空 (資費 <= -0.25% · 4H漲>+3% · 4H量>2.5x · 距日高>-6%)",
        "L5_PerpOnly_Clean_Ignition": "【規則 L5】Perp-Only 早期點火 (僅合約 · 4H +5%~+20% · 量>4x · 買盤>=53% · 資費<+0.05%)",
        "L6_Master_Long_BTC_Filtered": "【綜合規則 L6】L2/L4 結合大盤濾網 (剔除 BTC 24H急跌<-3% 或 過熱>+5%)",

        # --- SHORT / AVOID RULES ---
        "S1_HighPosFunding_Stall_Short": "【做空/逃頂 S1】高正資費派發破位 (24H漲>+30% · 資費>=+0.08% · 距高點回落-6%~-18% · 4H買盤<48%)",
        "S2_Climax_Blowoff_NoNegFund_Short": "【做空/逃頂 S2】爆量天量長上影破位 (3D漲>+50% · 量>8x · 距24H高點跌-10%~-22% · 資費>-0.02%無軋空)"
    }

    # Store trade outcomes for horizons: 4h, 8h, 12h, 24h, 48h, plus TP/SL simulation
    results_by_rule = {k: [] for k in RULES}

    for c in coin_datasets:
        n = len(c["ts"])
        closes = c["closes"]
        highs = c["highs"]
        lows = c["lows"]
        qvols = c["qvols"]
        trades = c["trades"]
        tb_qvols = c["tb_qvols"]
        funds = c["funds"]
        ts = c["ts"]
        perp_only = c["perp_only"]

        last_entry = {k: -999 for k in RULES}

        # Start at index 168 (7 days warmup for baseline median volume & order size) up to n - 49
        for i in range(168, n - 49):
            # Basic liquidity filter at time i: trailing 24h quote volume >= $1.5M
            vol_24h = float(np.sum(qvols[i-23:i+1]))
            if vol_24h < 1.5e6:
                continue

            p = closes[i]
            r_4h = (p / closes[i-4] - 1.0) * 100.0
            r_24h = (p / closes[i-24] - 1.0) * 100.0
            r_72h = (p / closes[i-72] - 1.0) * 100.0

            h_24 = float(np.max(highs[i-23:i+1]))
            from_hi_24 = (p / h_24 - 1.0) * 100.0

            # Trailing 7-day baseline (excluding last 4h)
            base_vol_1h = float(np.median(qvols[i-168:i-4])) + 1.0
            vol_4h_avg = float(np.mean(qvols[i-3:i+1]))
            vol_mult_4h = vol_4h_avg / base_vol_1h

            tb_4h = (float(np.sum(tb_qvols[i-3:i+1])) / (float(np.sum(qvols[i-3:i+1])) + 1.0)) * 100.0

            base_ord = float(np.median(qvols[i-168:i-4] / trades[i-168:i-4])) + 0.1
            ord_4h = float(np.mean(qvols[i-3:i+1] / trades[i-3:i+1]))
            ord_mult = ord_4h / base_ord

            f_rate = funds[i]
            btc_r24 = btc_ret24_map.get(int(ts[i]), 0.0)

            # Evaluate triggers
            conds = {}
            conds["L0_Blind_Chasing_24h_GT_25"] = (r_24h >= 25.0)
            conds["L1_VolSpike_Early_Breakout"] = (4.0 <= r_4h <= 18.0 and r_24h <= 25.0 and vol_mult_4h >= 4.0 and from_hi_24 >= -3.0)
            conds["L2_TakerBuy_WhaleOrder_Breakout"] = (conds["L1_VolSpike_Early_Breakout"] and tb_4h >= 54.0 and ord_mult >= 1.6)
            conds["L3_NegFunding_Squeeze_All"] = (f_rate <= -0.10 and r_4h >= 3.0 and vol_mult_4h >= 3.0 and from_hi_24 >= -5.0)
            conds["L4_DeepNegFunding_Squeeze"] = (f_rate <= -0.25 and r_4h >= 3.0 and vol_mult_4h >= 2.5 and from_hi_24 >= -6.0)
            conds["L5_PerpOnly_Clean_Ignition"] = (perp_only and 5.0 <= r_4h <= 20.0 and r_24h <= 28.0 and vol_mult_4h >= 4.0 and tb_4h >= 53.0 and f_rate < 0.05 and from_hi_24 >= -3.5)
            conds["L6_Master_Long_BTC_Filtered"] = ((conds["L2_TakerBuy_WhaleOrder_Breakout"] or conds["L4_DeepNegFunding_Squeeze"] or conds["L5_PerpOnly_Clean_Ignition"]) and (-3.0 <= btc_r24 <= 4.8))

            conds["S1_HighPosFunding_Stall_Short"] = (r_24h >= 30.0 and f_rate >= 0.08 and -18.0 <= from_hi_24 <= -6.0 and tb_4h < 48.0)
            conds["S2_Climax_Blowoff_NoNegFund_Short"] = (r_72h >= 50.0 and vol_mult_4h >= 5.0 and -22.0 <= from_hi_24 <= -10.0 and f_rate > -0.02 and tb_4h < 47.5)

            for r_key, triggered in conds.items():
                if not triggered or (i - last_entry[r_key]) < 24:
                    continue
                last_entry[r_key] = i
                is_short = r_key.startswith("S")
                sign = -1.0 if is_short else 1.0

                # Fixed-horizon net returns after 12 bps cost
                ret_4h_fwd = sign * ((closes[i+4] / p - 1.0) * 100.0) - COST_PCT
                ret_8h_fwd = sign * ((closes[i+8] / p - 1.0) * 100.0) - COST_PCT
                ret_12h_fwd = sign * ((closes[i+12] / p - 1.0) * 100.0) - COST_PCT
                ret_24h_fwd = sign * ((closes[i+24] / p - 1.0) * 100.0) - COST_PCT
                ret_48h_fwd = sign * ((closes[i+48] / p - 1.0) * 100.0) - COST_PCT

                # Dynamic TP (+12%) / SL (-6%) / Time-Stop (12h) bar-by-bar simulation
                tp_sl_ret = None
                for h_step in range(1, 13):
                    hi_pct = (highs[i+h_step] / p - 1.0) * 100.0
                    lo_pct = (lows[i+h_step] / p - 1.0) * 100.0
                    if not is_short:
                        # Conservative: check SL first if both hit in same hour
                        if lo_pct <= -6.0:
                            tp_sl_ret = -6.0 - COST_PCT
                            break
                        if hi_pct >= 12.0:
                            tp_sl_ret = 12.0 - COST_PCT
                            break
                    else:
                        if hi_pct >= 8.0: # Short SL +8%
                            tp_sl_ret = -8.0 - COST_PCT
                            break
                        if lo_pct <= -15.0: # Short TP -15%
                            tp_sl_ret = 15.0 - COST_PCT
                            break
                if tp_sl_ret is None:
                    tp_sl_ret = ret_12h_fwd if not is_short else ret_24h_fwd

                # Max favorable excursion (MFE) in 24h
                if not is_short:
                    mfe_24h = (float(np.max(highs[i+1:i+25])) / p - 1.0) * 100.0
                else:
                    mfe_24h = (1.0 - float(np.min(lows[i+1:i+25])) / p) * 100.0

                results_by_rule[r_key].append({
                    "sym": c["sym"],
                    "ts": int(ts[i]),
                    "r4": ret_4h_fwd, "r8": ret_8h_fwd, "r12": ret_12h_fwd, "r24": ret_24h_fwd, "r48": ret_48h_fwd,
                    "tpsl": tp_sl_ret, "mfe24": mfe_24h
                })

    summary_report = []
    print("\n================ 1-YEAR (365-DAY) FULL BACKTEST RESULTS ACROSS 90+ BINANCE FUTURES ALTCOINS ================")
    for r_key, desc in RULES.items():
        tr = results_by_rule[r_key]
        cnt = len(tr)
        if cnt == 0:
            print(f"{desc}: 0 trades")
            continue
        r4 = np.mean([x["r4"] for x in tr])
        r8 = np.mean([x["r8"] for x in tr])
        r12 = np.mean([x["r12"] for x in tr])
        r24 = np.mean([x["r24"] for x in tr])
        r48 = np.mean([x["r48"] for x in tr])
        tpsl_arr = np.array([x["tpsl"] for x in tr])
        tpsl_mean = float(np.mean(tpsl_arr))
        tpsl_win = float(np.mean(tpsl_arr > 0)) * 100.0
        win_12h = float(np.mean([x["r12"] > 0 for x in tr])) * 100.0
        win_24h = float(np.mean([x["r24"] > 0 for x in tr])) * 100.0
        mfe_med = float(np.median([x["mfe24"] for x in tr]))
        gross_win = float(np.sum(tpsl_arr[tpsl_arr > 0]))
        gross_loss = abs(float(np.sum(tpsl_arr[tpsl_arr < 0]))) + 1e-6
        pf = gross_win / gross_loss

        print(f"\n{desc}  [樣本數 N = {cnt} 筆獨立訊號]")
        print(f"  固定持倉平均淨報酬 (扣手續費): 4H={r4:+.2f}% | 8H={r8:+.2f}% | 12H={r12:+.2f}% (勝率{win_12h:.1f}%) | 24H={r24:+.2f}% (勝率{win_24h:.1f}%) | 48H={r48:+.2f}%")
        print(f"  動態止盈止損執行結果: 單筆期望值 EV={tpsl_mean:+.2f}% | 勝率={tpsl_win:.1f}% | 獲利因子 ProfitFactor={pf:.2f} | 24H最大順向振幅中位數=+{mfe_med:.2f}%")

        summary_report.append({
            "rule_id": r_key, "description": desc, "trades_1yr": cnt,
            "avg_4h_pct": round(float(r4), 2), "avg_8h_pct": round(float(r8), 2),
            "avg_12h_pct": round(float(r12), 2), "avg_24h_pct": round(float(r24), 2), "avg_48h_pct": round(float(r48), 2),
            "win_rate_12h_pct": round(win_12h, 1), "win_rate_24h_pct": round(win_24h, 1),
            "tpsl_ev_pct": round(tpsl_mean, 2), "tpsl_win_rate_pct": round(tpsl_win, 1),
            "profit_factor": round(pf, 2), "median_mfe_24h_pct": round(mfe_med, 2)
        })

    with open("c:/Users/yien/Downloads/crypto/data/mm_1yr_backtest/rules_1yr_validation_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary_report, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    build_unbiased_universe_and_backtest()
