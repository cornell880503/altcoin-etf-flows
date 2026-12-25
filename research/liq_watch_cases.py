#!/usr/bin/env python3
"""Crafted hours for the sell side of the watch (research/liq_watch.py: dif_step, liq_level, dif_decide, dif_texts
and decide() around them): the episode's ladder (the line, CoinKarma's BTC LIQ at -1 and at -2, the end), a table
from before the episode, a missing estimate, the ETF flow net inflow (silent) and turning negative during an
episode, hours without data, a state file from before 2026-12-25, initialization, and a fault inside the new part
(the report must still come out), and the file research/dif_sell_backtest.json missing. Run after any change
there: python3 research/liq_watch_cases.py (exit 1 if a case fails). For the whole report over real past hours: research/liq_watch_replay.py."""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import liq_watch as W  # noqa: E402

# the history the notices quote: a fixed copy of research/dif_sell_backtest.json's numbers of 2026-12-25, so the cases
# do not change when the backtest is refreshed
DH = {"out": {"base": {"24h": {"n": 899, "up": 428, "median": -0.001}, "72h": {"n": 893, "up": 406, "median": -0.0048}, "7d": {"n": 882, "up": 354, "median": -0.0107}},
              "l1": {"n": 20, "24h": {"n": 20, "up": 4, "median": -0.0073}, "72h": {"n": 20, "up": 5, "median": -0.0211}, "7d": {"n": 20, "up": 7, "median": -0.0325}},
              "l2": {"n": 7, "24h": {"n": 7, "up": 1, "median": -0.0133}, "72h": {"n": 7, "up": 0, "median": -0.0388}, "7d": {"n": 7, "up": 0, "median": -0.0765}}}}
fails = []
def check(name, cond, info=""):
    print(("ok   " if cond else "FAIL ") + name + (f"  [{info}]" if info and not cond else ""))
    if not cond:
        fails.append(name)

# ---- dif_step
check("step: off stays off above the line", W.dif_step(False, -990, -1200) == (False, None))
check("step: one hour is not enough", W.dif_step(False, -1200, -990) == (False, None))
check("step: two hours at the line turn it on", W.dif_step(False, -1000, -1000) == (True, "on"))
check("step: on stays on between the lines", W.dif_step(True, -700, -400) == (True, None))
check("step: exactly -500 is not above", W.dif_step(True, -500, -400) == (True, None))
check("step: two hours above -500 turn it off", W.dif_step(True, -499, -100) == (False, "off"))
check("step: no data changes nothing (on)", W.dif_step(True, None, -100) == (True, None))
check("step: no data changes nothing (off)", W.dif_step(False, -1500, None) == (False, None))

def obs(h, d, d1, e=None, e1=None, table=None, pub=float("nan"), zone="red", px=50000.0, b=1000.0, a=2000.0):
    return {"dif": d, "dif1": d1, "dif_b": b, "dif_a": a, "e": e, "e1": e1, "table": h - 5 if table is None else table, "pub_btc_v": pub,
            "hour": h, "px": px, "etf": None if zone is None else {"zone": zone}, "dif_hist": DH}

def run(seq, state=None):
    """seq: list of obs; returns the list of (hour, notices) and the final state."""
    st, log = dict(state or {}), []
    for o in seq:
        st, ev = W.dif_decide(st, o)
        log.append((o["hour"], ev))
    return log, st

H = 60000
# ---- an episode that starts at level 0 and climbs: line -> -1 (estimate) -> -2 (published) -> end
seq = [obs(H, -900, -800, e=-0.3, e1=-0.2),
       obs(H + 1, -1010, -900, e=-0.5, e1=-0.3),
       obs(H + 2, -1050, -1010, e=-0.6, e1=-0.5),                       # on, level 0
       obs(H + 3, -1300, -1050, e=-1.1, e1=-0.6),                       # one hour at -1: not yet
       obs(H + 4, -1350, -1300, e=-1.2, e1=-1.1),                       # level 1 by the estimate
       obs(H + 5, -1360, -1350, e=-1.3, e1=-1.2),                       # nothing new
       obs(H + 6, -1700, -1360, e=-1.9, e1=-1.3, table=H + 7, pub=-2.3),  # a table for hour H+6: level 2
       obs(H + 7, -1600, -1700, e=-2.4, e1=-2.3, table=H + 7, pub=-2.3),  # nothing new
       obs(H + 8, -450, -1600, e=0.1, e1=-2.4, table=H + 7, pub=-2.3),
       obs(H + 9, -300, -450, e=0.3, e1=0.1, table=H + 7, pub=-2.3, px=48500.0),   # off
       obs(H + 10, -200, -300, e=0.3, e1=0.3)]
log, st = run(seq)
ev = {h - H: e for h, e in log}
for k, v in ev.items():
    for t in v:
        print("   ", k, t)
check("ladder: nothing before two hours at the line", ev[0] == [] and ev[1] == [])
check("ladder: first notice at level 0 says the ratio is not there yet", len(ev[2]) == 1 and "賣方掛單偏重" in ev[2][0] and "還沒到" in ev[2][0] and "-0.6" in ev[2][0])
check("ladder: one hour at -1 gives nothing", ev[3] == [])
check("ladder: level 1 on the estimate two hours running", len(ev[4]) == 1 and ev[4][0].startswith("賣方掛單加深") and "≤ −1（-1.20）" in ev[4][0] and "過去 20 次" in ev[4][0])
check("ladder: no repeat at the same level", ev[5] == [])
check("ladder: level 2 on a published table of the episode", len(ev[6]) == 1 and "CoinKarma 公布 BTC LIQ -2.30（≤ −2，他們的 Caution）" in ev[6][0] and "全部下跌" in ev[6][0])
check("ladder: nothing more at level 2", ev[7] == [] and ev[8] == [])
check("ladder: the end, with the span, the low and the price change", len(ev[9]) == 1 and "賣方偏重結束" in ev[9][0] and "最低 -1,700" in ev[9][0] and "約 7 小時" in ev[9][0] and "期間 BTC -3.0%" in ev[9][0], ev[9])
check("ladder: state cleared after the end", st == {"dif": -200, "dif_sell": False, "dif_since": None, "dif_min": None, "dif_px": None, "dif_told": False, "dif_lv": 0}, st)

# ---- starts straight at level 1 / level 2
log, st = run([obs(H, -1100, -900, e=-1.0, e1=-0.4), obs(H + 1, -1150, -1100, e=-1.3, e1=-1.0)])
check("entry at level 1 quotes the level's history", len(log[1][1]) == 1 and "即時估計 BTC LIQ 連續 2 小時 ≤ −1（-1.30）" in log[1][1][0] and "72 小時後 5 次上漲" in log[1][1][0] and st["dif_lv"] == 1, log[1][1])
log, st = run([obs(H, -1500, -900, e=-2.1, e1=-0.4), obs(H + 1, -1600, -1500, e=-2.2, e1=-2.1)])
check("entry at level 2", len(log[1][1]) == 1 and "≤ −2（-2.20；−2 是他們的 Caution）" in log[1][1][0] and "7 天後全部下跌" in log[1][1][0] and st["dif_lv"] == 2, log[1][1])
log2, st2 = run([obs(H + 2, -1700, -1600, e=-2.5, e1=-2.2)], st)
check("no second notice after an entry at level 2", log2[0][1] == [])
# a table from before the episode does not count
log, st = run([obs(H, -1100, -900, e=-0.4, e1=-0.3), obs(H + 1, -1150, -1100, e=-0.5, e1=-0.4, table=H - 2, pub=-2.6)])
check("a table that describes an hour before the episode is ignored", len(log[1][1]) == 1 and "還沒到" in log[1][1][0] and st["dif_lv"] == 0, log[1][1])
log, st = run([obs(H, -1100, -900, e=-0.4, e1=-0.3), obs(H + 1, -1150, -1100, e=-0.5, e1=-0.4, table=H + 1, pub=-1.4)])
check("a table that describes the first hour of the episode counts (level 1, published)", "CoinKarma 公布 BTC LIQ -1.40（≤ −1）" in log[1][1][0] and st["dif_lv"] == 1, log[1][1])
# the estimate missing
log, st = run([obs(H, -1100, -900), obs(H + 1, -1150, -1100)])
check("no estimate: the plain notice", len(log[1][1]) == 1 and log[1][1][0].endswith("賣方掛單偏重"), log[1][1])
# NaN published value
log, st = run([obs(H, -1100, -900, pub=float("nan"), table=H), obs(H + 1, -1150, -1100, pub=float("nan"), table=H + 1)])
check("NaN published value is ignored", len(log[1][1]) == 1 and st["dif_lv"] == 0)
log, st = run([obs(H, -1100, -900, pub=np.float64(-2.5), table=H), obs(H + 1, -1150, -1100, pub=np.float64(-2.5), table=H + 1)])
check("numpy value works", st["dif_lv"] == 2)

# ---- ETF net inflow: silent; the notice comes if the flow turns negative during the episode; no end notice if never told
log, st = run([obs(H, -1100, -900, zone="in"), obs(H + 1, -1150, -1100, zone="in"), obs(H + 2, -1200, -1150, zone="in", e=-1.5, e1=-1.4)])
check("net inflow: on, silent", all(e == [] for _, e in log) and st["dif_sell"] and not st["dif_told"] and st["dif_lv"] == 0, st)
log2, st2 = run([obs(H + 3, -300, -1200, zone="in"), obs(H + 4, -100, -300, zone="in")], st)
check("net inflow: the end is silent too", all(e == [] for _, e in log2) and not st2["dif_sell"])
log3, st3 = run([obs(H + 3, -800, -1200, zone="out", e=-1.5, e1=-1.4)], st)
check("flow turns negative during an episode: told then, with the level", len(log3[0][1]) == 1 and log3[0][1][0].startswith("ETF 30 天不再是淨流入") and st3["dif_told"] and st3["dif_lv"] == 1, log3[0][1])
print("   ", log3[0][1][0])
log4, st4 = run([obs(H + 4, -100, -800, zone="in"), obs(H + 5, -90, -100, zone="in")], st3)
check("told episode ends while the flow is net inflow again: the end is still said", len(log4[1][1]) == 1 and "賣方偏重結束" in log4[1][1][0])
log, st = run([obs(H, -1100, -900, zone=None), obs(H + 1, -1150, -1100, zone=None)])
check("no ETF data: the notice is given", len(log[1][1]) == 1)

# ---- hours without data
log, st = run([obs(H, -1100, -900), obs(H + 1, -1150, -1100), obs(H + 2, None, -1150), obs(H + 3, -100, None), obs(H + 4, -50, -100)])
check("gaps: no notice and no crash on missing hours; off needs two known hours", [len(e) for _, e in log] == [0, 1, 0, 0, 1], [len(e) for _, e in log])

# ---- decide(): the whole state step with the new part; an old state file (no dif fields); initialization; a fault in the new part
base_obs = {"table": H - 3, "hour": H, "pub_btc": "Hold", "pub_btc_v": 0.2, "pub_overall": "Hold", "pub_tot": "Hold", "e": -1.2, "e1": -1.1, "t": -900.0, "t1": -800.0,
            "etf": {"zone": "red", "date": "2026-12-24"}, "etf_hist": None, "stop": None, "px": 50000.0, "bfx": None, "bfx_hist": {},
            "dif": -1100.0, "dif1": -1050.0, "dif_b": 1000.0, "dif_a": 2100.0, "dif_hist": DH}
old = {"table": H - 3, "hour": H - 1, "green_pub": False, "btc_on": False, "green_est": False, "overall": "Hold", "tot": 0, "e": -0.5, "t": -900,
       "etf_date": "2026-12-24", "etf_zone": "red", "bfx_evt": "2026-12-05", "stop_low": 41311}
st, ev = W.decide(old, base_obs)
check("decide: a state from before this version gets the notice on the first run where the rule holds", len(ev) == 1 and "賣方掛單偏重" in ev[0] and st["dif_sell"] and st["dif_told"] and st["dif_lv"] == 1, ev)
check("decide: the old fields are all still there", all(k in st for k in ("table", "hour", "green_pub", "btc_on", "green_est", "overall", "tot", "e", "t", "etf_zone", "bfx_evt", "stop_low")), st)
st2, ev2 = W.decide(st, dict(base_obs, hour=H + 1))
check("decide: no repeat the next hour", ev2 == [], ev2)
st0, ev0 = W.decide({}, base_obs)
check("decide: initialization says nothing and marks the episode as told", ev0 == [] and st0["dif_sell"] and st0["dif_told"], (ev0, st0))
calm = dict(base_obs, dif=-300.0, dif1=-200.0, e=0.4, e1=0.3)
st_c, ev_c = W.decide(old, calm)
check("decide: nothing when the book is balanced", ev_c == [] and st_c["dif_sell"] is False and st_c["dif"] == -300, ev_c)
# green arrow event and the sell side are independent: a fresh table that lights the arrow still reports as before
fresh = dict(calm, table=H, pub_btc="Buy", pub_btc_v=3.4, pub_overall="Buy")
st_g, ev_g = W.decide(old, fresh)
check("decide: the old events are unchanged (green arrow lit)", len(ev_g) == 1 and ev_g[0].startswith("CoinKarma 公布的綠色箭頭亮起"), ev_g)
orig = W.dif_decide
W.dif_decide = lambda prev, obs: (_ for _ in ()).throw(ValueError("boom"))
try:
    st_f, ev_f = W.decide(st, dict(base_obs, hour=H + 1, table=H, pub_btc="Buy", pub_btc_v=3.4, pub_overall="Buy"))
    check("decide: a fault in the new part keeps the report going and the sell-side state as it was",
          any("綠色箭頭亮起" in x for x in ev_f) and st_f["dif_sell"] == st["dif_sell"] and st_f["dif_since"] == st["dif_since"] and st_f["dif_lv"] == st["dif_lv"], (ev_f, st_f))
finally:
    W.dif_decide = orig
# dif_texts never returns a line without data, and survives a state without the new fields
check("texts: no data, no line", W.dif_texts({}, {H: None}, H, None, DH) == (None, [], ""))
dq = {h: (-300.0, 1700.0, 2000.0) for h in range(H - 23, H + 1)}
line, why, brief = W.dif_texts(old, dq, H, -0.2, DH)
check("texts: an old state gives the neutral line", "在 ±1,000 之間" in line and why == [] and brief == "、BTC 掛單差 -300 BTC", line)
line, why, brief = W.dif_texts(old, dq, H, -0.2, {})
check("texts: without the backtest file the line is still there", "掛單差" in line)
line, why, brief = W.dif_texts(dict(st, dif_min=-1100), {**dq, H: (-1100.0, 1000.0, 2100.0)}, H, -1.2, {})
check("texts: an episode without the backtest file still has its sentence", len(why) == 2 and "賣方掛單偏重" in why[0], why)
dq1 = {**dq, H: (-1010.0, 1500.0, 2510.0)}
check("texts: first hour at the line", "第 1 小時" in W.dif_texts(old, dq1, H, -0.2, DH)[0])
dq2 = {**dq, H: (1200.0, 2500.0, 1300.0)}
check("texts: buy side", "買方偏重" in W.dif_texts(old, dq2, H, 1.2, DH)[0])
print("\nFAILED:" if fails else "\nall passed", fails)
sys.exit(1 if fails else 0)
