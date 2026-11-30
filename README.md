# 加密貨幣「真實收益・回購銷毀・淨供給變化率」基本面研究儀表板 (v2.0)

本儲存庫包含 **加密貨幣「價值捕捉率・毛銷毀率・淨供給變化率」基本面研究儀表板**（`index.html` / `crypto_revenue_dashboard.html`）以及完整代幣經濟學（Tokenomics）評估框架說明。

儀表板自動串接 **DefiLlama API**（1天 `24H` / 1週 `7D` / 1個月 `30D` 手續費、協議淨收入、持幣者價值捕捉）與 **CoinGecko API**（即時價格、市值 `MCap`、完全稀釋估值 `FDV`、流通量 `Circulating Supply`、總供應量 `Total Supply`、最大上限 `Max Supply`）。

---

## 一、 核心研究框架：為何「高 APY」不等於「高通縮」？

在分析 DeFi 與公鏈代幣時，許多數據平台顯示的「年化收益率（APY）」其實是 **「單日或單月回購、銷毀或分潤價值的年化市值比率」**，並不完全等於真正的代幣銷毀率，更不等於投資人的年化報酬率。

本專案將代幣價值捕捉嚴格拆分為四個核心指標：

| 核心指標 | 計算公式與概念 | 經濟意義與研究用途 |
| :--- | :--- | :--- |
| **① 年化價值捕捉率 (÷ MCap)** | $\frac{\text{期間 Holders Revenue 年化}}{\text{流通市值 (Market Cap)}}$ | 衡量協議對流通盤的整體回饋規模（包含穩定幣分紅、回購入國庫、回購銷毀），**不等於持幣人直接領到的利息，亦不等於銷毀率**。 |
| **② 年化實際回購率 (÷ FDV)** | $\frac{\text{期間實際公開市場買回金額年化}}{\text{完全稀釋估值 (FDV)}}$ | 衡量在考慮所有未解鎖代幣後，協議有多大實質資金能力在二級市場支撐代幣買盤。 |
| **③ 實際毛銷毀年化率 (Gross Burn)** | $\frac{\text{年化實際永久銷毀代幣顆數}}{\text{期初總供給 (Total Supply)}}$ | 僅計算**真正永久移出供給（打入黑洞或從帳本抹除）**的代幣速度；鎖倉分潤或回購入國庫暫存者皆為 `0%`。 |
| **④ 實際淨供給變化率 (Net Supply Change)** | $\frac{\text{新增增發 (Emissions/區塊獎勵)} - \text{實際銷毀 (Burn)}}{\text{總供給 (Total Supply)}}$ | **決定代幣是否真正通縮的終極指標**。負值代表實質淨通縮（供給收縮），正值代表淨增發（通膨）。 |

> **核心原則**：回購率衡量資金回饋能力，銷毀率衡量代幣移除速度，淨通縮率衡量供給變化，而投資報酬率還取決於需求、估值、風險與市場價格——四者不可混為一談。

---

## 二、 五大不同「經濟權益」分類與實證拆解

### 1. 🔥 真正永久銷毀（True Burn）：`CAKE`、`UNI`、`HYPE`、`PUMP`、`RAY`、`JTO`
平台產生收入 $\rightarrow$ 產生代幣公開市場購買需求 $\rightarrow$ 將代幣永久移出供給。

* **`CAKE` (PancakeSwap)**：
  * 具備可直接驗證的鏈上淨通縮紀錄（已連續 37 個月實現淨通縮）。
  * **實證計算（以 2026 年 9 月為例）**：當月實際銷毀 `296.4 萬枚 CAKE`，同時增發 `65.3 萬枚 CAKE`，**單月淨減少 `231.1 萬枚 CAKE`（單月淨通縮 `-0.70%`）**。若相同月淨減少率維持 12 個月，複利推估全年總供給縮減約：
    $$1 - (1 - 0.007)^{12} \approx 8.08\%$$
* **`UNI` (Uniswap)**：
  * 通過 `UNIfication` 提案並擴展至 v4 後，透過各鏈 `TokenJar` 與 `Firepit` 智能合約，將已啟用池之協議費 **100% 轉換為 `UNI` 永久銷毀**（另已一次性銷毀國庫 1 億枚 `UNI`）。無新增印鈔通膨，機制極為清晰。
* **`HYPE` (Hyperliquid)**：
  * 高達 97%～99% 交易手續費自動注入鏈上無私鑰之 `Assistance Fund` 買入 `HYPE` 並移出流通供給，HIP-1 拍賣費直接銷毀（目前已從 10 億枚上限減少約 4,846 萬枚）。
  * **估值注意**：絕對回購規模全網第一（30D 逾 6,400 萬美元），對流通市值（MCap）年化買盤比率約 `3.3%～3.4%`，但因流通率僅約 `25.2%`、FDV 較高，相對 FDV 之年化回購率約 `0.86%`，需留意未流通供給的釋放壓力。
* **`PUMP` (Pump.fun)**：
  * 官方披露約 45%～50% 收入導向市場回購及銷毀，規模龐大；惟收入高度依賴迷因幣發射週期，且未來回購政策具可變更風險。
* **`RAY` (Raydium) & `JTO` (Jito)**：
  * `RAY` 透過合約固定抽取 12% Swap 費與 25% LaunchLab 費用自動回購銷毀；`JTO` 透過 JIP-38 將 DAO 擴展營收 100% 用於每 Epoch 自動回購銷毀。

---

### 2. ⚖️ 混合型回購與分潤（Hybrid Buyback & Distribute）：`SKY`、`PENDLE`、`SYRUP`、`JUP`
* **`SKY` (原 MakerDAO)**：
  * 一部分協議盈餘用於回購銷毀，一部分分配給質押者。官方明確說明**其質押獎勵來自協議盈餘資金支持的公開市場回購，而非新印出 `SKY`**。
  * 優勢在於高達 `99.9%` 全流通、最大供給受限，且收入源自穩定幣（`USDS`）、借貸與 RWA 美債信用業務，抗交易量週期波動。
* **`PENDLE`、`SYRUP`、`JUP`**：
  * 皆在公開市場執行代幣回購（產生真實買盤），但買回後分別用於分發給 `sPENDLE` 質押者、注入 `Syrup Strategic Fund`、或存入 Jupiter `Litterbox Trust` 長期鎖倉，因此**有回購買盤但毛銷毀率為 `0%`**。

---

### 3. 🔒 鎖倉分潤／入國庫暫存・無永久銷毀（Fee Share / Treasury, No Burn）：`GMX`、`AERO`、`CRV`
這一組在數據網站上的「年化價值捕捉率」往往高達 12%～40%，最容易被誤判為高通縮代幣：

* **`GMX`**：
  * 雖然部分交易費在市場買回 `GMX`，但根據官方文件，**購回之代幣目前累積於 Treasury（國庫），質押獎勵分配仍處於暫停狀態**（等待特定價格條件才會恢復）。因此既非已實現銷毀率（毛銷毀率 `0%`），也不代表當下買入即可領取該收益。
* **`AERO` (Aerodrome)**：
  * 畫面上的高比率主要反映 `veAERO` 鎖倉投票者的交易費與賄選分潤。此外，Aerodrome 官方在 2026 年公布的**參考年化增發率（Emissions）約 `+10.9%`**——未鎖倉之普通持幣者不僅無法領取分潤，還會承受供給通膨。
* **`CRV` (Curve Finance)**：
  * 將協議部分收入以 `crvUSD` 穩定幣分配給符合資格的 `veCRV` 持有人（最長鎖倉 4 年），完全不涉及 `CRV` 銷毀（毛銷毀率 `0%`），且每年仍有流動性挖礦排放。

---

### 4. ⏸️ 有協議收入・當期回購暫停或未開啟：`AAVE`、`MORPHO`、`ENA`、`LDO`
* **`AAVE`**：
  * Aave 官方文件說明，回購之 `AAVE` 進入 `DAO Ecosystem Reserve`（用於質押獎勵或補助），並非永久銷毀；且自 2026 年 4 月相關事件後回購曾暫停，截至 10 月下旬最近 30 日鏈上實際回購為 `\$0`。
  * 因此儀表板將其**當期回購與銷毀率誠實列為 `0%`**，與其強勁的協議淨收入（30D 約 `\$4.94M`）分開列示。投資價值來自其高達 `96.5%` 的全流通低稀釋結構、成熟借貸護城河與未來重啟回購的選擇權。
* **`MORPHO`**：
  * TVL 突破 110 億美元、30 日總利息費用逾 2,326 萬美元，但目前尚未開啟協議抽成與分潤開關（屬於金融科技成長選擇權）。

---

### 5. ⛓️ 公鏈底層銷毀 vs. 區塊增發：`BNB`、`TRX`、`ETH`、`SOL`
公鏈代幣說明了**「有銷毀不一定代表淨通縮」**，必須扣除每日區塊與驗證者獎勵：

* **`TRX` (TRON) 案例驗證**：
  * TRON 手續費雖會永久銷毀 `TRX`（按 24H 約 `\$81.7萬` 折算，單日銷毀約 `247 萬枚 TRX`，年化毛銷毀率約 `0.95%`）。
  * 但依照官方區塊獎勵參數，理論每日新增約 `391.6 萬枚 TRX`（年化增發約 `+1.50%`）。若每日銷毀維持 247 萬枚，**反而代表每日淨增加約 `144.6 萬枚 TRX`（年化淨增發 `+0.55%`）**；唯有單日銷毀超過 391.6 萬枚時才會進入實質淨通縮。
* **`BNB` (BNB Chain)**：
  * 無區塊增發印鈔，結合鏈上 `BEP-95` 即時燃燒與每季 `Auto-Burn`，近 12 個月實質淨通縮約 `-4.80%`。

---

## 三、 價值投資研究優先級排序（通縮與價值捕捉品質）

以**「銷毀機制的可驗證性」、「供給紀律（流通率與增發率）」及「長期收入品質」**綜合排序（非短期漲幅預測）：

| 研究優先級 | 代幣 | 經濟權益分類 | 核心入選 / 分類理由 |
| :---: | :--- | :--- | :--- |
| **1** | **`CAKE`** | 🔥 真正永久銷毀 | 已具備連續 37 個月鏈上可驗證淨通縮實績（9月淨減 231.1萬枚），流通率 96.8%，FDV 相對低估。 |
| **2** | **`UNI`** | 🔥 真正永久銷毀 | `TokenJar` + `Firepit` 協議費轉永久銷毀機制清晰透明，無新增印鈔通膨，多鏈與 v4 擴展性強。 |
| **3** | **`SKY`** | ⚖️ 混合回購與分潤 | 質押獎勵源自盈餘回購而非印鈔，99.9% 全流通且最大供給受限，穩定幣與信用收入抗週期。 |
| **4** | **`HYPE`** | 🔥 真正永久銷毀 | 絕對回購規模全網最強（30D 逾 6,400 萬美元），惟需考慮高 FDV 與未流通代幣供給壓力。 |
| **5** | **`PUMP`** | 🔥 真正永久銷毀 | 回購銷毀規模大、全稀釋回購率高，但收入週期性極高且回購政策具可變更風險。 |
| **另列** | **`AAVE`、`MORPHO`** | ⏸️ 待恢復 / 未開啟 | 借貸基本面與市場地位極強，惟當期實際鏈上回購與銷毀為 `0%`，應將現有業務與未來回購恢復潛力分開估值。 |
| **另列** | **`AERO`、`CRV`、`GMX`** | 🔒 鎖倉分潤 / 入國庫 | 屬於有鎖倉條件之分潤型（或入國庫暫停發放），伴隨代幣增發或無永久銷毀，應使用不同估值方法。 |

---

## 四、 每日鏈上數據與銷毀顆數驗證資源

| 平台 / 代幣 | 官方數據與鏈上追蹤看板連結 | 追蹤內容 |
| :--- | :--- | :--- |
| **全市場總榜** | • [DefiLlama Holders Revenue](https://defillama.com/holders)<br>• [DefiLlama Protocol Revenue](https://defillama.com/revenue)<br>• [DefiLlama Protocol Fees](https://defillama.com/fees) | 每日更新全市場手續費、協議淨收入、持幣者價值捕捉排名 |
| **`HYPE`** | • [Hypurrscan (Assistance Fund)](https://hypurrscan.io/) | 即時追蹤 Assistance Fund 鏈上買單、持倉與拍賣銷毀 |
| **`UNI`** | • [Dune: @uniswaplabs UNI Burn Tracker](https://dune.com/uniswaplabs) | 追蹤各鏈 `TokenJar` 餘額與 `Firepit` 永久銷毀顆數 |
| **`CAKE`** | • [Dune: @pancakeswap Burn & Mint](https://dune.com/pancakeswap) | 驗證每週 `CAKE` 銷毀量、鑄造增發量與淨通縮率 |
| **`SKY`** | • [MakerBurn / Sky Tracker](https://makerburn.com/) | 即時追蹤穩定幣盈餘池與智慧引擎鏈上回購紀錄 |
| **`ETH`** | • [Ultrasound.money](https://ultrasound.money/) | 即時追蹤 EIP-1559 銷毀 vs. PoS 增發與淨供給變化 |
| **`BNB`** | • [BNBBurn.info](https://www.bnbburn.info/) | 即時追蹤 BEP-95 區塊銷毀與季度 Auto-Burn 數據 |
| **`TRX`** | • [Tronscan Supply & Burn Charts](https://tronscan.org/#/data/charts/supply) | 每日更新 `TRX` 銷毀顆數 vs. 區塊獎勵增發顆數 |

---

## 五、 如何使用本儲存庫之互動儀表板

1. **本地端直接開啟**：下載並雙擊 `index.html` 或 `crypto_revenue_dashboard.html`，瀏覽器載入時將自動連線 **DefiLlama** 與 **CoinGecko** 公開 API 更新最新數據。
2. **GitHub Pages 線上瀏覽**：於 GitHub 儲存庫 `Settings` $\rightarrow$ `Pages` 將 Source 設為 `main` 分支，即可透過 `https://yienou.github.io/crypto/` 隨時線上查看。
3. **內建功能**：
   * **🧮 年化價值捕捉與淨供給變化估算器**：自由調整每日回購金額、MCap、FDV、實際執行銷毀比例與年化增發率，一鍵帶入 `HYPE`、`CAKE`、`UNI`、`GMX`、`AERO`、`TRX` 等實證情境。
   * **📊 週期與分類切換**：支援 `30D（推薦）` / `7D` / `24H` 切換，以及依五大經濟權益分類篩選、CSV 完整報表匯出與深淺色主題切換。


---

## 六、 Transformer & Attention 加密貨幣 15 分鐘線 (15m) 預測與交易回測 (`BTCUSDT` & `ETHUSDT`)

本專案亦實作了近年最新 Transformer 與 Attention 量化交易論文架構，並針對比特幣（`BTCUSDT`）與以太坊（`ETHUSDT`）執行過去一年（`2025-11-30 19:15` 至 `2026-11-30 19:00`，每幣種 **35,040 根 15 分鐘 K 線**，外加前置 7,200 根 15m K 線熱身訓練集）的 **Walk-Forward 滾動樣本外回測**（每 60 天 = 5,760 根 15m K 線重新訓練 PyTorch 模型，扣除雙邊調倉手續費 5 bps）。

* **回測主程式**：`transformer_crypto_backtest_15m.py`
* **互動式回測視覺化儀表板**：`transformer_backtest_dashboard.html`
* **完整回測結果 JSON**：`data/transformer_backtest_15m_results.json`

### 1. 最新代表性論文與開源 GitHub 檢索對照表

| 論文標題與時間 | 識別碼與連結 | 對應開源 GitHub (已驗證 Checked) | 核心 Attention 機制與可移植模組 |
| :--- | :--- | :--- | :--- |
| **CryptoGAT: Are Time Series Models Effective for Cryptocurrency Forecasting?** (2026-06) | [arXiv:2606.27670](https://arxiv.org/abs/2606.27670) | [FanBroWell/CryptoGAT](https://github.com/FanBroWell/CryptoGAT) | 指出單一幣種時間序列注意力（如單變數 PatchTST）在極端波動下易失效，提出將預測轉為**跨資產圖注意力 (Cross-Asset Attention)**。 |
| **TFT-ACB-XML: Customized Temporal Fusion Transformer & Attention-BiLSTM** (2026-02) | [arXiv:2602.12380](https://arxiv.org/abs/2602.12380) | [thuml/Time-Series-Library](https://github.com/thuml/Time-Series-Library) | 結合 TFT **變數選擇網路 (Variable Selection Network, VSN)**、日內時段位置編碼與雙向循環注意力層，並於決策層進行多模型集成。 |
| **Hybrid Attention-Based Transformer + GRU for Cryptocurrency Prices** (2025-04) | [arXiv:2504.17079](https://arxiv.org/abs/2504.17079) | [AndrzejMiskow/TradeAI](https://github.com/AndrzejMiskow/TradeAI-Advancing-Algorithmic-Trading-Systems-with-Time-Series-Transformer-for-Cryptocurrency-Data) | 以 GRU 提取局部高頻 K 線序列動態，再交由 Multi-Head Self-Attention 捕捉長程趨勢與跨週期依賴。 |
| **TLOB: Transformer with Dual Attention for Price Trend Prediction** (2025-02) | [arXiv:2502.15757](https://arxiv.org/abs/2502.15757) | [LeonardoBerti00/TLOB](https://github.com/LeonardoBerti00/TLOB) | 提出空間（跨特徵）與時間（跨時間步）雙重注意力機制（Dual Attention），並強調將交易成本納入趨勢標籤定義。 |
| **PRICE: Systematic Study of LLM Adaptation for Bitcoin Forecasting** (2026-09) | [arXiv:2609.05235](https://arxiv.org/abs/2609.05235) | 作者實驗框架 (arXiv 全文) | 驗證量化 LLaMA-3 結合 LoRA 與遞迴推論在比特幣短線預測上可媲美專用時序基礎模型。 |
| **Trading with the Momentum Transformer** & **OmniFormer PatchTST** | [arXiv:2112.08534](https://arxiv.org/abs/2112.08534)<br>[arXiv:2211.14730](https://arxiv.org/abs/2211.14730) | • [kieranjwood/trading-momentum-transformer](https://github.com/kieranjwood/trading-momentum-transformer)<br>• [TheQuantScientist/OmniFormer](https://github.com/TheQuantScientist/OmniFormer)<br>• [thuml/iTransformer](https://github.com/thuml/iTransformer) | 直接以**可微分夏普比率 (Differentiable Sharpe Ratio)** 為損失函數輸出目標倉位，並採用 **RevIN (可逆實例正規化)** 解決加密貨幣非平穩價格偏移。 |

---

### 2. 近一年 15 分鐘線 (35,040 根 K 線) 樣本外回測實績總結 (`2025-11-30` ~ `2026-11-30`)

#### (A) 比特幣 (`BTCUSDT` · 期初 `\$91,346.67` $\rightarrow$ 期末 `\$58,325.13`)
| 策略名稱 | 累計淨報酬 | 超額報酬 (vs B&H) | 夏普比率 (Sharpe) | 最大回撤 (Max DD) | 波段勝率 | 15m 調倉次數 | 期末淨值 (\$10K起始) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **🔥 Multi-Scale Attention Ensemble (TFT+Patch+GAT 多空)** | **+11.19%** | **+47.44%** | **1.02** | **-10.18%** | **50.0%** | 273 | **\$11,119.37** |
| **⚡ Momentum Transformer 15m (VSN+GRU+Self-Attention 多空)** | **+5.80%** | **+42.05%** | **0.57** | **-10.53%** | 41.3% | 253 | **\$10,579.66** |
| **🕸️ iTransformer-CryptoGAT 15m (跨資產注意力多空)** | **+3.95%** | **+40.20%** | **0.37** | -12.75% | 44.3% | 672 | **\$10,394.92** |
| **🛡️ Momentum Transformer 15m (純現貨做多/空手 Long-Only)** | -3.70% | +32.55% | -0.52 | -11.22% | 40.3% | 135 | \$9,630.31 |
| **🧩 PatchTST + RevIN 15m (單一幣種區塊注意力多空)** | -8.81% | +27.44% | -0.71 | -14.65% | 47.2% | 509 | \$9,119.16 |
| **📏 傳統 15m 均線趨勢策略 (8H/48H SMA Crossover)** | -16.54% | +19.71% | -0.24 | -28.73% | 30.4% | 476 | \$8,346.09 |
| **💎 Buy & Hold (買入並持有基準 Benchmark)** | -36.25% | 0.00% | -0.80 | -42.95% | -- | 1 | \$6,375.13 |

#### (B) 以太坊 (`ETHUSDT` · 期初 `\$3,031.79` $\rightarrow$ 期末 `\$1,629.24`)
| 策略名稱 | 累計淨報酬 | 超額報酬 (vs B&H) | 夏普比率 (Sharpe) | 最大回撤 (Max DD) | 波段勝率 | 15m 調倉次數 | 期末淨值 (\$10K起始) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **⚡ Momentum Transformer 15m (VSN+GRU+Self-Attention 多空)** | **+1.01%** | **+47.34%** | **0.14** | -16.70% | 41.4% | 281 | **\$10,101.12** |
| **🔥 Multi-Scale Attention Ensemble (TFT+Patch+GAT 多空)** | **+0.55%** | **+46.88%** | **0.11** | **-16.39%** | 44.9% | 353 | **\$10,055.15** |
| **🛡️ Momentum Transformer 15m (純現貨做多/空手 Long-Only)** | -3.87% | +42.46% | -0.30 | **-14.96%** | 33.8% | 131 | \$9,612.70 |
| **🧩 PatchTST + RevIN 15m (單一幣種區塊注意力多空)** | -3.90% | +42.43% | -0.15 | -18.21% | **48.7%** | 555 | \$9,609.64 |
| **🕸️ iTransformer-CryptoGAT 15m (跨資產注意力多空)** | -13.00% | +33.33% | -0.67 | -29.70% | 41.7% | 612 | \$8,699.60 |
| **💎 Buy & Hold (買入並持有基準 Benchmark)** | -46.33% | 0.00% | -0.73 | -55.86% | -- | 1 | \$5,367.23 |
| **📏 傳統 15m 均線趨勢策略 (8H/48H SMA Crossover)** | -47.56% | -1.23% | -0.89 | -54.58% | 31.1% | 476 | \$5,244.12 |


---

## 七、 幣安合約「莊家控盤幣」15m 微結構操盤演進與全市場 503 檔合約掃描 (`EVAA` / `EUL` / `ARIA` 等)

針對高爆發力之莊家介入幣種，本專案全面掃描了 **Binance Futures 全市場 503 檔山寨幣 USDT 永續合約**過去一年的歷史量價與衍生品數據，並針對典型代表 **`EVAAUSDT`、`EULUSDT`、`ARIAUSDT`** 收集近一年各 **35,041 根 15 分鐘 K 線（15m OHLCV、成交筆數、Taker 主動市價買盤 CVD）**、**15m 未平倉量（Open Interest）**、**歷史資金費率（Funding Rate）** 與 **大戶持倉多空比 vs. 散戶人數多空比**。

* **互動式 15m 操盤演進與全市場雷達儀表板**：`mm_manipulation_radar.html`
* **全市場 503 檔合約掃描結果 JSON**：`data/mm_study/binance_futures_1yr_mm_scan.json`
* **Top 40 莊家控盤幣衍生品強化資料庫**：`data/mm_study/binance_futures_top_mm_enriched.json`
* **EVAA / EUL / ARIA 15m 微結構摘要**：`data/mm_study/mm_15m_microstructure_summary.json`

### 1. 從 10.5 萬根 15m K 線提煉出的「莊家四階段操盤鐵律」

| 操盤階段 | 15 分鐘線 (15m) 微結構與衍生品量化特徵 | `EVAA` / `EUL` / `ARIA` 實證數據 |
| :--- | :--- | :--- |
| **階段一：平時死水吸籌期**<br>(Perp-Only 鎖籌) | • 全市場 Top 35 歷史妖幣 **100% 為「僅上幣安合約、無幣安現貨 (Perp-Only)」**（或流通市值 <\$3,500萬的老幣）。<br>• 平時每 15m 成交額中位數僅 **\$1.9萬～\$2.8萬美元**，平均單筆成交額僅 **\$33～\$37**（做市機器人微單維持盤口）。 | • `EVAA` 平時 15m 均量 **\$28,195**（單筆 \$37.1）<br>• `EUL` 平時 15m 均量 **\$21,786**（單筆 \$33.1）<br>• `ARIA` 平時 15m 均量 **\$19,023**（單筆 \$33.4） |
| **階段二：合約建倉與點火突破**<br>(Volume & Whale Order Spike) | • 點火瞬間單根 15m 成交量暴增為平時的 **400 倍 ～ 3,700 倍**。<br>• 15m **Taker 主動市價買盤佔比衝上 `65% ~ 91%`**，單筆成交金額放大 **2.5 倍 ～ 6.5 倍**（主力大單直接掃穿薄盤口）。<br>• 5 日內合約未平倉量（OI）暴增 **`+500% ~ +998%`**。 | • `EVAA` 5D OI 從 \$1,795萬 $\rightarrow$ **\$1.97億 (+998.3%)**，15m 量爆 **3,237x**<br>• `EUL` 5D OI 從 \$127萬 $\rightarrow$ **\$1,071萬 (+740.1%)**，15m 量爆 **873.5x**，主動買盤 **77.0%**<br>• `ARIA` 歷史 5 波點火 15m 量爆 **272x ~ 3,782x**，主動買盤最高 **83.5%** |
| **階段三：多空剪刀差暴力軋空**<br>(Whale Long vs Retail Short) | • **核心發現（散戶反指標鐵律）**：主升段散戶認為「漲太多」而進場摸頂做空，導致 **散戶多空比 (`Retail L/S`) 暴跌至 `0.30 ~ 0.90`**，或 **資金費率跌至極端負值 (`-0.4% ~ -2.0%`)**。<br>• 同時 **大戶持倉多空比 (`Top Trader L/S`) 高達 `1.38 ~ 2.18`**（多空剪刀差 `> +0.80`），莊家利用散戶空單爆倉買盤一路軋空翻倍。 | • `EVAA`：大戶 L/S **1.85** vs 散戶 L/S **0.32**（76%散戶做空，剪刀差 **+1.53**）<br>• `FIGHT`：大戶 L/S **1.38** vs 散戶 L/S **0.40**（剪刀差 **+0.99**，24h 暴漲 +125%）<br>• `ARIA`：大戶 L/S **2.17** vs 散戶 L/S **0.92**（剪刀差 **+1.25**）<br>• `EUL`：資金費率打至跌停 **-2.0000%**，期現負溢價 **-7.51%** |
| **階段四：高位派發與抄底陷阱**<br>(48H Dump & Retail Long Trap) | • **歷史 15 次點火事件見頂後 48 小時內 100% 回撤 `-29% ~ -48%`**，長期從峰值崩跌 **`-85% ~ -99.5%`**。<br>• 在暴跌 `-90%` 的漫長陰跌期，散戶反而瘋狂抄底做多（**散戶多空比飆升至 `3.50 ~ 6.59`**，即 80%～87% 散戶在做多），全數成為莊家流動性出口。 | • `EVAA` 前4次點火後 48H 回撤：**-46.3%、-48.7%、-29.4%、-39.6%**<br>• `EUL` 過去一年5次點火後 48H 回撤：**-29.2%、-40.4%、-30.6%、-31.0%、-28.9%**<br>• 陰跌期散戶抄底受困：`PLAY` 散戶 L/S **6.59**（跌 -97.6%）、`TRADOOR` 散戶 L/S **4.86**（跌 -96.8%）、`LYN` 散戶 L/S **4.63**（跌 -96.8%） |
