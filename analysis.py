"""
Trader Performance vs Market Sentiment — Analysis
Primetrade.ai Data Science Intern Assignment

Run: python analysis.py
Requires: data/historical_data.csv, data/fear_greed_index.csv
Outputs: outputs/charts/*.png, outputs/tables/*.csv, printed summary stats
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os

sns.set_style("whitegrid")
plt.rcParams["figure.dpi"] = 110
CHART_DIR = "outputs/charts"
TABLE_DIR = "outputs/tables"
os.makedirs(CHART_DIR, exist_ok=True)
os.makedirs(TABLE_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# PART A — DATA PREPARATION
# ---------------------------------------------------------------------------
print("=" * 70)
print("PART A: DATA PREPARATION")
print("=" * 70)

trades = pd.read_csv("data/historical_data.csv")
fg = pd.read_csv("data/fear_greed_index.csv")

print(f"\nhistorical_data.csv -> rows: {trades.shape[0]:,}, cols: {trades.shape[1]}")
print(f"fear_greed_index.csv -> rows: {fg.shape[0]:,}, cols: {fg.shape[1]}")

print("\nMissing values (historical_data.csv):")
print(trades.isnull().sum()[trades.isnull().sum() > 0] if trades.isnull().sum().sum() else "None found")
print("\nMissing values (fear_greed_index.csv):")
print(fg.isnull().sum()[fg.isnull().sum() > 0] if fg.isnull().sum().sum() else "None found")

print(f"\nDuplicate rows -> trades: {trades.duplicated().sum()}, fear/greed: {fg.duplicated().sum()}")

# --- Timestamps & alignment ---
trades["datetime"] = pd.to_datetime(trades["Timestamp IST"], format="%d-%m-%Y %H:%M", errors="coerce")
trades["date"] = trades["datetime"].dt.date
fg["date"] = pd.to_datetime(fg["date"]).dt.date

print(f"\nTrade data date range: {trades['date'].min()} -> {trades['date'].max()}")
print(f"Sentiment data date range: {fg['date'].min()} -> {fg['date'].max()}")

# Collapse 5-way sentiment into a coarser Fear / Neutral / Greed bucket for
# cleaner comparisons, while keeping the original 5-class label too.
sent_map = {
    "Extreme Fear": "Fear",
    "Fear": "Fear",
    "Neutral": "Neutral",
    "Greed": "Greed",
    "Extreme Greed": "Greed",
}
fg["sentiment_3"] = fg["classification"].map(sent_map)
fg = fg.rename(columns={"classification": "sentiment_5"})

# ---------------------------------------------------------------------------
# Build trade-level flags
# ---------------------------------------------------------------------------
# A "closing" trade is one that realizes PnL. Direction labels like
# Close Long/Short cover most of these, but some Sell rows also realize
# non-zero Closed PnL (e.g. spot-style exits), so the most reliable signal
# is simply Closed PnL != 0 -- that IS the realized-PnL event.
trades["is_close"] = trades["Closed PnL"] != 0
trades["is_win"] = trades["Closed PnL"] > 0
trades["is_long"] = trades["Direction"].str.contains("Long") | (trades["Side"] == "BUY")

# ---------------------------------------------------------------------------
# Daily per-account aggregation (key metrics)
# ---------------------------------------------------------------------------
daily = (
    trades.groupby(["Account", "date"])
    .agg(
        daily_pnl=("Closed PnL", "sum"),
        n_trades=("Direction", "count"),
        n_closes=("is_close", "sum"),
        n_wins=("is_win", "sum"),
        avg_trade_size_usd=("Size USD", "mean"),
        total_volume_usd=("Size USD", "sum"),
        n_long=("is_long", "sum"),
        total_fees=("Fee", "sum"),
    )
    .reset_index()
)
daily["win_rate"] = np.where(daily["n_closes"] > 0, daily["n_wins"] / daily["n_closes"], np.nan)
daily["long_ratio"] = daily["n_long"] / daily["n_trades"]
daily["net_pnl_after_fee"] = daily["daily_pnl"] - daily["total_fees"]

# Merge sentiment onto each account-day
daily = daily.merge(fg[["date", "sentiment_3", "sentiment_5", "value"]], on="date", how="left")
before = len(daily)
daily = daily.dropna(subset=["sentiment_3"])
print(f"\nAccount-days before sentiment merge: {before:,}; after (matched to sentiment): {len(daily):,}")

daily.to_csv(f"{TABLE_DIR}/daily_account_metrics.csv", index=False)
print(f"Saved: {TABLE_DIR}/daily_account_metrics.csv  ({daily.shape[0]:,} rows)")

# ---------------------------------------------------------------------------
# PART B — ANALYSIS
# ---------------------------------------------------------------------------
print("\n" + "=" * 70)
print("PART B: ANALYSIS")
print("=" * 70)

# --- B1: Performance by sentiment ---
perf_by_sent = (
    daily.groupby("sentiment_3")
    .agg(
        avg_daily_pnl=("daily_pnl", "mean"),
        median_daily_pnl=("daily_pnl", "median"),
        avg_win_rate=("win_rate", "mean"),
        pct_profitable_days=("daily_pnl", lambda x: (x > 0).mean() * 100),
        avg_trades_per_day=("n_trades", "mean"),
        avg_trade_size_usd=("avg_trade_size_usd", "mean"),
        avg_long_ratio=("long_ratio", "mean"),
        n_account_days=("daily_pnl", "count"),
    )
    .reindex(["Fear", "Neutral", "Greed"])
)
print("\nPerformance & behavior by sentiment bucket:")
print(perf_by_sent.round(3))
perf_by_sent.to_csv(f"{TABLE_DIR}/performance_by_sentiment.csv")

perf_by_sent5 = (
    daily.groupby("sentiment_5")
    .agg(avg_daily_pnl=("daily_pnl", "mean"),
         avg_win_rate=("win_rate", "mean"),
         avg_trades_per_day=("n_trades", "mean"))
    .reindex(["Extreme Fear", "Fear", "Neutral", "Greed", "Extreme Greed"])
)
perf_by_sent5.to_csv(f"{TABLE_DIR}/performance_by_sentiment_5class.csv")

# --- Drawdown proxy: worst single-day loss & % negative days, by sentiment ---
dd = daily.groupby("sentiment_3").agg(
    avg_worst_day=("daily_pnl", lambda x: x.min()),
    p5_daily_pnl=("daily_pnl", lambda x: np.percentile(x, 5)),
    pct_negative_days=("daily_pnl", lambda x: (x < 0).mean() * 100),
).reindex(["Fear", "Neutral", "Greed"])
print("\nDrawdown proxy by sentiment:")
print(dd.round(2))
dd.to_csv(f"{TABLE_DIR}/drawdown_proxy_by_sentiment.csv")

# --- Chart 1: Avg daily PnL & win rate by sentiment ---
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
order = ["Fear", "Neutral", "Greed"]
colors = ["#d9534f", "#f0ad4e", "#5cb85c"]
axes[0].bar(perf_by_sent.index, perf_by_sent["avg_daily_pnl"], color=colors)
axes[0].set_title("Avg Daily PnL per Trader by Sentiment")
axes[0].set_ylabel("USD")
axes[0].axhline(0, color="black", linewidth=0.8)
axes[1].bar(perf_by_sent.index, perf_by_sent["avg_win_rate"] * 100, color=colors)
axes[1].set_title("Avg Win Rate by Sentiment")
axes[1].set_ylabel("%")
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/01_pnl_winrate_by_sentiment.png")
plt.close()

# --- Chart 2: Behavior — trade frequency, size, long ratio by sentiment ---
fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
axes[0].bar(perf_by_sent.index, perf_by_sent["avg_trades_per_day"], color=colors)
axes[0].set_title("Avg Trades / Day / Trader")
axes[1].bar(perf_by_sent.index, perf_by_sent["avg_trade_size_usd"], color=colors)
axes[1].set_title("Avg Trade Size (USD)")
axes[2].bar(perf_by_sent.index, perf_by_sent["avg_long_ratio"] * 100, color=colors)
axes[2].set_title("Avg Long Ratio (%)")
axes[2].axhline(50, color="black", linewidth=0.8, linestyle="--")
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/02_behavior_by_sentiment.png")
plt.close()

# --- Chart 3: Drawdown proxy ---
fig, ax = plt.subplots(figsize=(6.5, 4.2))
ax.bar(dd.index, dd["pct_negative_days"], color=colors)
ax.set_title("% of Account-Days with Negative PnL, by Sentiment")
ax.set_ylabel("%")
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/03_drawdown_proxy.png")
plt.close()

# ---------------------------------------------------------------------------
# B3: Segmentation
# ---------------------------------------------------------------------------
acct_summary = (
    daily.groupby("Account")
    .agg(
        total_pnl=("daily_pnl", "sum"),
        avg_trade_size=("avg_trade_size_usd", "mean"),
        avg_trades_per_day=("n_trades", "mean"),
        overall_win_rate=("win_rate", "mean"),
        win_rate_std=("win_rate", "std"),
        active_days=("date", "count"),
    )
    .reset_index()
)

size_median = acct_summary["avg_trade_size"].median()
freq_median = acct_summary["avg_trades_per_day"].median()
winrate_median = acct_summary["overall_win_rate"].median()

acct_summary["size_segment"] = np.where(acct_summary["avg_trade_size"] >= size_median, "Large size", "Small size")
acct_summary["freq_segment"] = np.where(acct_summary["avg_trades_per_day"] >= freq_median, "Frequent", "Infrequent")
acct_summary["consistency_segment"] = np.where(
    acct_summary["win_rate_std"] <= acct_summary["win_rate_std"].median(), "Consistent", "Inconsistent"
)
acct_summary.to_csv(f"{TABLE_DIR}/account_segments.csv", index=False)

daily_seg = daily.merge(
    acct_summary[["Account", "size_segment", "freq_segment", "consistency_segment"]], on="Account", how="left"
)

# Segment x sentiment PnL table
seg1 = daily_seg.groupby(["size_segment", "sentiment_3"])["daily_pnl"].mean().unstack().reindex(columns=order)
seg2 = daily_seg.groupby(["freq_segment", "sentiment_3"])["daily_pnl"].mean().unstack().reindex(columns=order)
seg3 = daily_seg.groupby(["consistency_segment", "sentiment_3"])["daily_pnl"].mean().unstack().reindex(columns=order)
seg1.to_csv(f"{TABLE_DIR}/segment_size_x_sentiment.csv")
seg2.to_csv(f"{TABLE_DIR}/segment_freq_x_sentiment.csv")
seg3.to_csv(f"{TABLE_DIR}/segment_consistency_x_sentiment.csv")

print("\nSegment: Large vs Small trade-size traders — avg daily PnL by sentiment")
print(seg1.round(2))
print("\nSegment: Frequent vs Infrequent traders — avg daily PnL by sentiment")
print(seg2.round(2))
print("\nSegment: Consistent vs Inconsistent traders — avg daily PnL by sentiment")
print(seg3.round(2))

fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
for ax, seg_df, title in zip(
    axes, [seg1, seg2, seg3], ["Size Segment", "Frequency Segment", "Consistency Segment"]
):
    seg_df.plot(kind="bar", ax=ax, color=colors)
    ax.set_title(f"Avg Daily PnL — {title}")
    ax.set_ylabel("USD")
    ax.axhline(0, color="black", linewidth=0.8)
    ax.legend(title="Sentiment", fontsize=8)
plt.tight_layout()
plt.savefig(f"{CHART_DIR}/04_segments_by_sentiment.png")
plt.close()

# ---------------------------------------------------------------------------
# Summary print for quick eyeballing
# ---------------------------------------------------------------------------
print("\n" + "=" * 70)
print("KEY NUMBERS (for write-up)")
print("=" * 70)
fear_pnl = perf_by_sent.loc["Fear", "avg_daily_pnl"]
greed_pnl = perf_by_sent.loc["Greed", "avg_daily_pnl"]
print(f"Avg daily PnL, Fear days:  {fear_pnl:.2f} USD")
print(f"Avg daily PnL, Greed days: {greed_pnl:.2f} USD")
print(f"Win rate, Fear:  {perf_by_sent.loc['Fear','avg_win_rate']*100:.1f}%")
print(f"Win rate, Greed: {perf_by_sent.loc['Greed','avg_win_rate']*100:.1f}%")
print(f"Trades/day, Fear:  {perf_by_sent.loc['Fear','avg_trades_per_day']:.2f}")
print(f"Trades/day, Greed: {perf_by_sent.loc['Greed','avg_trades_per_day']:.2f}")
print(f"Long ratio, Fear:  {perf_by_sent.loc['Fear','avg_long_ratio']*100:.1f}%")
print(f"Long ratio, Greed: {perf_by_sent.loc['Greed','avg_long_ratio']*100:.1f}%")

print("\nDone. Charts in outputs/charts/, tables in outputs/tables/")
