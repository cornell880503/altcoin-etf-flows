# CoinKarma's "BTC 10% Orderbook DIF" on the sell side (their posts of 2026-12-20 and 2026-12-25)

**The posts.** [12-20](https://x.com/coinkarma_/status/2134575987916472794): the BTC order-book difference has shown
"liquidity bias" several times since early December, and its extremes went with short-term turns; the chart marks
the panel green above +2,000 BTC and red below -1,000. [12-25](https://x.com/coinkarma_/status/2136444024827310341):
a recap of their paid strategy (Ultron Signal), a long opened 12-11 and closed 12-25 19:01 UTC+8 with the same panel
at -941 (lines at +-1,000 on that chart). Kevin asked what signal that was and whether we had it. We had the buy
side (the watch gave a notice before each of the three entries); we had nothing for the sell side. He said yes
(12-25) to a line in the hourly report and a notice when the difference falls below -1,000 BTC.

**Their definition.** Bids minus asks within 10 % of the price on a coin's spot book, in the coin
([guide](https://docs.coinkarma.co/english/indicators-guide/liq): default lines +-2,000; their recent charts use
-1,000 for red). It is the same book their BTC LIQ standardizes as a ratio.

**Our series.** Binance spot, the hour's last sample (`data/ck/live/binspot`, from 2026-10-31 10:00 UTC):
`liq_watch.dif_btc`. Checked against the one number of theirs we can read (the label on the 12-25 chart, candle
closing 19:00 UTC+8): -941, ours -962. Their red marks on the 12-20 chart (12-07/08, 12-10) are our only hours at
-1,000 or lower (12-07: 2, 12-09/10: 10). 1,323 hours; 12 at -1,000 or lower, one at -1,500.

**Why the history is not our own.** Eight weeks hold two episodes. So the history is CoinKarma's published BTC LIQ
(their Telegram tables, three a day since 2025-02), fitted on our book at the table hours: BTC LIQ = 0.99 +
3.03 ln(bids / asks), r 0.93 (161 tables). A level of theirs is therefore a ratio (-1: bids 0.52 of asks; -2: 0.37;
-3: 0.27), and a ratio is a difference in BTC only at a given depth:

| bids + asks within 10 % | -1,000 BTC is their BTC LIQ of | their -1 is | their -2 is |
|---|---|---|---|
| 3,300 BTC (lower quartile of the last 30 days; the episodes of 12-07 and 12-09) | -0.9 | -1,040 BTC | -1,500 BTC |
| 4,100 BTC (median of the last 30 days; 12-25) | -0.5 | -1,290 BTC | -1,860 BTC |
| 4,900 BTC (upper quartile) | -0.3 | -1,550 BTC | -2,230 BTC |

**What it has meant** (`research/dif_sell_backtest.py`, `dif_sell_backtest.json`). The first table of a spell at the
level or lower (none in the 24 hours before), entered at the close of the candle the table describes, by the ETFs'
30-day flow as it was known then; BTC's return afterwards; p = the share of random draws of as many tables from the
same periods with as few rises or fewer.

| | cases | 24 h later up | 72 h later up (median) | 7 d later up (median) |
|---|---|---|---|---|
| ETF net outflow, all tables | 907 | 48 % | 45 % (-0.5 %) | 40 % (-1.1 %) |
| ETF net outflow, BTC LIQ <= -1 | 20 | 4 (p 0.01) | 5 (-2.1 %; p 0.05) | 7 (-3.2 %; p 0.41) |
| ETF net outflow, BTC LIQ <= -2 (their Caution) | 7 | 1 (p 0.08) | 0 (-3.9 %; p 0.02) | 0 (-7.6 %; p 0.03) |
| ETF net inflow, all tables | 1,143 | 53 % | 51 % (+0.1 %) | 54 % (+0.3 %) |
| ETF net inflow, BTC LIQ <= -1 | 52 | 40 % (p 0.05) | 38 % (-0.7 %; p 0.03) | 52 % (+0.1 %) |
| ETF net inflow, BTC LIQ <= -2 | 22 | 59 % | 55 % (+0.7 %) | 55 % (+0.3 %) |

- It is the book, not the bounce: 17 of the 20 came with the price 5 % or more above its 7-day low; all outflow
  tables after such a bounce rose 45 % / 46 % / 43 % of the time, those 17 rose 3 / 5 / 7 times.
- The neighbours: at -0.75 the 72-hour count is ordinary (13 of 28); from -1 to -1.5 it is 22-26 %. Counting a
  spell only after 72 hours or 7 days without one leaves 16 and 9 cases with 31-33 % up after 72 hours.
- 2025: 16 cases, 4 up after 72 hours; 2026: 4 cases, 1 up. The seven at -2: 2025-03-03, 03-06, 03-24, 04-02,
  08-22, 2026-01-14, 12-09; 7 days later -6 % to -15 %.
- While the ETFs' flow was positive the readings were common (about four spells a month) and meant
  little: a slightly weaker three days, nothing after a week, nothing at -2.

**What fails.** At -1 the week ahead is no different by the count (7 of 20 up against 40 %); the cases cluster
(seven in March 2025); seven cases at -2 is seven cases. The level in BTC is not a level of the ratio: on 12-25 the
difference sat at -962 to -993 for four hours with the ratio at 0.61-0.63, their BTC LIQ about -0.5, where the
history shows nothing. And it does not reproduce Ultron's exit: their rules are not public, and their panel read
-941 at the close, above their own red line.

**Added to the watch (2026-12-25).** `research/liq_watch.py`:
- a line in every report: the difference for the last three hours, bids and asks in BTC, the 24-hour range, the
  state against the +-1,000 lines;
- one episode (`dif_decide`): it starts with the difference at -1,000 BTC or lower two hours running; the first
  notice says which level the ratio is at (and that it is not there yet when their BTC LIQ is above -1); one more
  notice each time their BTC LIQ reaches -1 or -2 for the first time in the episode (a published table that
  describes an hour of the episode, or our estimate two hours running); it ends with the difference above -500 two
  hours running. No notice while the ETFs' 30-day flow is net inflow (the line stays);
- the verdict quotes the history of the deepest level reached while an episode lasts.
`fetch.yml` refreshes the JSON once a day with the other two backtests.

**What it would have said** (the rule replayed over our series with the estimate as it was knowable; the whole
report replayed for 494 hours, 12-05 to 12-25: 382 of the 385 first lines that were really published come out
identical, the other three are the last three notices below; the saved reports start 12-09 20:09):

| report (UTC+8) | BTC | notice |
|---|---|---|
| 12-07 15:09 | 48,118 | sell-heavy: -1,048 BTC, bids 0.49 of asks, estimate -1.7 |
| 12-07 22:09 | 46,620 | over after 7 hours, lowest -1,137 |
| 12-09 22:09 | 49,610 | sell-heavy: -1,149 BTC, bids 0.51 of asks, estimate -1.0 |
| 12-10 00:09 | 50,560 | deeper: their table says BTC LIQ -2.49 |
| 12-10 11:09 | 48,934 | over after 13 hours, lowest -1,512 |

From the 12-07 notice BTC was -1.1 % a day later, +1.5 % after three days, -1.3 % after seven; from the 12-09 notice
-2.9 %, -3.5 %, -11.7 %. On 12-25 it gives nothing: the difference did not cross the line.
