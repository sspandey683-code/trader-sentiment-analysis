# Insights: Trader Performance vs Market Sentiment

## Methodology (brief)

211,224 Hyperliquid trades across 32 accounts (2023-05-01 → 2025-05-01) were aggregated to
one row per **account-day** (daily PnL, win rate, trade count, avg trade size, long/short
ratio) and joined to the daily Fear/Greed Index classification (collapsed from 5 classes to
Fear / Neutral / Greed). 2,340 account-days had a matching sentiment label. Accounts were also
split into three independent behavioral segments via median split: trade size (Large/Small),
frequency (Frequent/Infrequent), and consistency (win-rate variance). Full numbers are in
`outputs/tables/`; charts are in `outputs/charts/`.

## Key insights

**1. Performance is not worse on Fear days — if anything, it's better.**
Average daily PnL per trader was **$5,185 on Fear days vs. $4,144 on Greed days** (Neutral:
$3,439). Win rate was fairly flat across regimes (84.2% Fear / 85.6% Greed), and the share of
profitable account-days actually rose slightly from Fear (60.4%) to Greed (64.3%). This cohort
does not show the "panic and lose money" pattern often assumed for Fear regimes — average
PnL is driven up on Fear days by a smaller number of large, high-conviction positions (see
insight 3).
*(Chart: `01_pnl_winrate_by_sentiment.png`)*

**2. Traders are notably more active — and more long-biased — during Fear than Greed.**
Average trades/day/trader was **105.4 on Fear days vs. 76.9 on Greed days**, and the average
trade size was also larger in Fear ($8,530) than Greed ($5,955). The long ratio was **71.7% on
Fear days vs. 64.4% on Greed days** — traders in this dataset lean into buying more, not less,
when the market is fearful, consistent with a "buy the fear" / contrarian-accumulation stance
rather than sentiment-driven capitulation.
*(Chart: `02_behavior_by_sentiment.png`)*

**3. The sentiment effect is concentrated in the large-size trader segment.**
Splitting accounts by trade size (median split): **large-size traders average $9,540/day in
PnL on Fear days vs. only $3,347 on Greed days** — a >2.5x swing. Small-size traders show the
opposite, milder pattern ($2,576 Fear vs. $4,590 Greed). Frequent traders similarly do best in
Fear ($7,955) vs. Greed ($4,942), while infrequent traders are flatter across regimes. In other
words: **sentiment timing matters most for large, active positions — it's a weak signal for
small/infrequent traders.**
*(Chart: `04_segments_by_sentiment.png`)*

**Supporting note on risk (drawdown proxy):** since there's no equity-curve/leverage field, we
proxy drawdown with the share of negative-PnL account-days and the 5th-percentile daily PnL.
Negative days are actually *more* common in Fear (12.0%) than Greed (7.6%), and the 5th‑percentile
daily loss is also worse in Fear (‑$3,485 vs. ‑$174) — so higher average returns in Fear come with
higher variance/tail risk, not a free lunch. (`outputs/tables/drawdown_proxy_by_sentiment.csv`)

## Strategy rules of thumb

1. **Segment-conditional sizing:** For the large-size / high-conviction trader segment, lean
   into Fear and Extreme Fear regimes (increase allocation/size modestly) and de-risk on Extreme
   Greed days — this segment's historical edge and volume are both concentrated in Fear regimes.
   For small/infrequent traders, sentiment-based timing shows little edge in this data — prioritize
   fixed-fractional risk sizing over sentiment timing.

2. **Pair frequency with a tail-risk cap:** Because Fear-day returns come with meaningfully worse
   tail outcomes (5th-percentile day of ‑$3,485 vs. ‑$174 in Greed) even though the average is
   higher, any "increase activity in Fear" rule should be paired with a hard per-day loss cap or
   reduced max position size on the worst-case side, not just a straightforward frequency increase.

## Limitations
- No leverage/account-equity field in the source data — leverage and true drawdown are proxied
  (trade size/frequency for risk appetite, % negative days / 5th-percentile PnL for drawdown).
- Only 32 accounts; segment averages can be swung by a handful of large accounts, so treat these
  as directional patterns to investigate further, not statistically definitive conclusions.
- Sentiment applied at daily resolution only.
