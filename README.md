# Trader Performance vs Market Sentiment (Hyperliquid)

Primetrade.ai — Data Science / Analytics Intern Assignment (Round 0)

Analysis of how Bitcoin market sentiment (Fear/Greed Index) relates to trader behavior and
performance on Hyperliquid.

## Repo structure

```
.
├── data/
│   ├── historical_data.csv          # Hyperliquid trade-level history
│   └── fear_greed_index.csv         # Daily Fear/Greed classification
├── trader_sentiment_analysis.ipynb  # Main notebook (Part A + Part B, runnable end to end)
├── analysis.py                      # Same analysis as a plain script (for quick re-runs / CI)
├── outputs/
│   ├── charts/                      # PNG charts referenced in the write-up
│   └── tables/                      # CSV output tables (daily metrics, segment breakdowns)
├── INSIGHTS.md                      # 1-page write-up: methodology, insights, strategy recs
└── README.md
```

## Setup

Requires Python 3.9+ and:

```bash
pip install pandas numpy matplotlib seaborn
```

(Optional, to run the notebook interactively: `pip install jupyter`)

## How to run

**Option A — script (fastest):**

```bash
python analysis.py
```

This prints Part A (data profiling) and Part B (analysis) results to the console and writes
all charts to `outputs/charts/` and all tables to `outputs/tables/`.

**Option B — notebook:**

```bash
jupyter notebook trader_sentiment_analysis.ipynb
```

Run all cells top to bottom. Both `data/historical_data.csv` and `data/fear_greed_index.csv`
must be present in `data/` (already included in this repo).

## Methodology summary

1. **Data prep:** Loaded both CSVs, confirmed no missing values / duplicates in either file.
   Parsed `Timestamp IST` into a `date` field on the trade data and `date` on the sentiment
   data, then aggregated trades to **one row per account per calendar day** (daily_pnl,
   trade count, win rate, avg trade size, long/short ratio, fees), and left-joined the daily
   Fear/Greed classification onto each account-day.
2. **Sentiment buckets:** The Fear/Greed Index has 5 classes (Extreme Fear, Fear, Neutral,
   Greed, Extreme Greed). We keep the 5-class label for granular views but do most
   comparisons on a collapsed 3-class bucket (Fear / Neutral / Greed) for statistical power,
   since only 32 accounts are in the dataset.
3. **Metrics:** daily PnL per account, win rate (wins / trades with non-zero realized PnL),
   trades/day, avg trade size (USD), long ratio, and a drawdown proxy (% of negative-PnL
   account-days, 5th-percentile daily PnL).
4. **Segmentation:** Accounts are split into 3 independent behavioral segments via median
   splits: trade size (Large/Small), trading frequency (Frequent/Infrequent), and PnL
   consistency (Consistent/Inconsistent, based on win-rate variance across days).

See `INSIGHTS.md` for full results, charts, and recommendations.

## Known limitations

- The trade data has **no explicit leverage or account-equity column**, so leverage and true
  drawdown (peak-to-trough equity) cannot be computed directly. Trade size (USD) and trading
  frequency are used as proxies for risk appetite, and % of negative-PnL days / 5th-percentile
  daily PnL is used as a drawdown proxy. This is flagged wherever it's used.
- Only 32 unique accounts are present — segment-level averages can be dominated by one or two
  large accounts, so segment results are directional rather than statistically conclusive.
- Sentiment is daily-resolution; any intraday sentiment swings aren't captured.
