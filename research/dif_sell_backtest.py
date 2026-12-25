#!/usr/bin/env python3
"""The sell side of CoinKarma's "BTC 10% Orderbook DIF" (their posts of 2026-12-20 and 2026-12-25): bids minus asks
within 10 % of the price, in BTC. Their charts colour it red below -1,000 BTC; on 2026-12-25 their paid strategy
closed a long with the panel at -941. Kevin asked (2026-12-25) for a line in the hourly watch and a notice when it
falls below -1,000. This is the test of what such a reading has meant; research/liq_watch.py quotes the numbers.

1. Our own series: Binance spot, the hour's last sample (data/ck/live/binspot, from 2026-10-31 10:00 UTC), the
   same two numbers the watch's estimate of their BTC LIQ takes the ratio of. One value of theirs to check it
   against (the label on their chart of 2026-12-25 19:00 UTC+8): -941, ours -962; their red marks (12-07/08, 12-10)
   are our hours at -1,000 or lower (12-07, 12-09/10). The watch's rule (liq_watch.dif_decide) replayed over it,
   with the estimate as it was knowable: every notice it would have given is listed (five: 12-07 on and off,
   12-09 on, 12-10 deeper and off). Eight weeks hold two episodes, so this says nothing about odds.
2. The history therefore comes from CoinKarma's own published BTC LIQ (their Telegram tables, three a day, from
   2025-02): a standardized ratio of the same book. "map": their BTC LIQ = a + b ln(bids / asks) on our book at the
   table hours (r 0.93), so a level of theirs is a ratio (-1: bids 0.52 of asks; -2: 0.37), and a ratio is a
   difference in BTC only at a given depth (bids + asks): at 3,300 BTC (the lower quartile of the last 30 days, and
   the depth during the episodes of 12-07 and 12-09) -1 is -1,040 BTC and -2 is -1,500; at the median, 4,100 BTC,
   -1 is -1,290 and -1,000 BTC is only -0.5. So the watch's first notice says which level the ratio is at, and it
   gives one more notice when their BTC LIQ reaches -1 and when it reaches -2.
3. Events: the first table of a spell at the level or lower (none in the 24 hours before), entered at the close
   of the candle the table describes, by the ETFs' 30-day flow as it was known then (btc_etf30: net inflow, or net
   outflow including their red zone). BTC's return 24 hours, 72 hours and 7 days later against every table of the
   same periods, with a permutation p for the number of rises (random tables of those periods, the same count).

What comes out (2026-12-25):
- ETF net outflow, BTC LIQ -1 or lower: 20 cases (16 in 2025, 4 in 2026). Higher 24 hours later in 4 (all tables
  48 %; p 0.01), 72 hours later in 5 (45 %; p 0.05, median -2.1 %), 7 days later in 7 (40 %; no difference in the
  count, median -3.2 % against -1.1 %). 17 of the 20 came after a bounce of 5 % or more off the 7-day low; tables
  after such a bounce rose 45 % / 46 % / 43 % of the time, so it is the book and not the bounce;
- ETF net outflow, -2 or lower (their Caution): 7 cases, 1 higher after 24 hours, none after 72 hours (median
  -3.9 %) or 7 days (-7.6 %); p 0.01-0.03. Seven cases;
- the neighbours: at -0.75 the 72-hour count is ordinary (13 of 28), from -1 to -1.5 it is 22-26 %; with a spell
  defined by 72 hours or 7 days without one the cases fall to 16 and 9 and the 72-hour share is 31-33 %;
- ETF net inflow: -1 or lower was common (52 cases, most of 2025) and meant little (72 hours later 38 % up against
  51 %, 7 days later 52 % against 54 %); -2 or lower nothing (55 %). The watch gives no notice then;
- what fails: -1 says little about the week ahead by the count (7 of 20 up against 40 %); the cases cluster
  (seven in March 2025); and the level in BTC is not a level of the ratio: on 2026-12-25 the difference stood at
  -990 with the ratio at 0.61, their BTC LIQ about -0.5, where the history shows nothing.
Output: research/dif_sell_backtest.json and a printout."""
import bisect
import datetime as dt
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "research"))
import binance_spot_ws as bws  # noqa: E402
import btc_etf30 as E  # noqa: E402
import ck_liq as C  # noqa: E402
import liq_watch as W  # noqa: E402

OUT = os.path.join(ROOT, "research", "dif_sell_backtest.json")
HORIZONS = {"24h": 24, "72h": 72, "7d": 168}
GAP_H = 24  # a spell: the first table at the level with none in the 24 hours before
BOUNCE = 0.05  # "after a bounce": the price this far above its 7-day low
DRAWS = 5000
CK_LABEL = ("2026-12-25T10", -941)  # their chart's label at 2026-12-25 19:00 UTC+8 (the candle that closed then), read off the post


def r4(x):
    return None if x is None else round(float(x), 4)


def zone_fn():
    """h -> the ETF zone ("in" / "out" / "red") as it was known at hour h (a session counts from the next day 09:00 UTC)."""
    rows = E.load()
    zs = E.zones(E.flow30(rows), [r[0] for r in rows])
    known = [(C.hidx(E.settled_at(d).strftime("%Y-%m-%dT%H")), z) for d, z in zs]
    ks = [k for k, _ in known]

    def at(h):
        i = bisect.bisect_right(ks, h) - 1
        return known[i][1] if i >= 0 else None
    return at


# ---------------------------------------------------------------- CoinKarma's published BTC LIQ
def tables(P, D, zone_at, zones):
    """[(grid index of the candle the table describes, update hour, BTC LIQ)] for the tables in the given ETF zones."""
    out = []
    for j, u in enumerate(P["hours"]):
        u, v = int(u), P["v"]["btc_liq"][j]
        i = u - 1 - D.h0
        if np.isfinite(v) and 0 <= i < D.n and zone_at(u) in zones:
            out.append((i, u, float(v)))
    return out


def first_tables(P, D, zone_at, zones, thr, gap=GAP_H):
    """The first table of each spell at thr or lower (none in the `gap` hours before), kept if the zone then is one of `zones`."""
    out, last, prev = [], -10 ** 9, False
    for j, u in enumerate(P["hours"]):
        u, v = int(u), P["v"]["btc_liq"][j]
        if not np.isfinite(v):
            continue
        on = v <= thr
        if on and not prev and u - last >= gap:
            i = u - 1 - D.h0
            if 0 <= i < D.n and zone_at(u) in zones:
                out.append((i, u, float(v)))
        if on:
            last = u
        prev = on
    return out


def stats(px, ev, pool=None, rng=None):
    """n and, per horizon, how many were higher, the median return and the median of the lowest point on the way;
    p_up: the share of random draws from `pool` (the same count) with as few rises or fewer."""
    out = {"n": len(ev)}
    for k, H in HORIZONS.items():
        o = [x for x in (C.fwd_h(px, e[0], H) for e in ev) if x]
        if not o:
            continue
        r = np.array([x[0] for x in o])
        s = {"n": len(o), "up": int((r > 0).sum()), "share": round(float((r > 0).mean()), 6), "median": r4(np.median(r)), "low": r4(np.median([x[1] for x in o]))}
        if pool is not None and rng is not None and len(pool[k]) > len(o):
            sims = np.array([(rng.choice(pool[k], len(o), replace=False) > 0).sum() for _ in range(DRAWS)])
            s["p_up"] = round(float((sims <= s["up"]).mean()), 3)
        out[k] = s
    return out


def listing(px, ev, zone_at):
    out = []
    for i, u, v in ev:
        row = {"table": C.hstr(u), "zone": zone_at(u), "btc_liq": round(v, 2), "px": round(float(px[i]))}
        for k, H in HORIZONS.items():
            x = C.fwd_h(px, i, H)
            row[k] = r4(x[0]) if x else None
        out.append(row)
    return out


def proxy(P, D, zone_at):
    px = D.close["BTC"]
    rng = np.random.default_rng(7)
    out = {"what": "CoinKarma's published BTC LIQ: the first table of each spell at the level or lower, by the ETFs' 30-day flow as known then; BTC's return afterwards",
           "levels": {"l1": W.LIQ_L1, "l2": W.LIQ_L2}, "gap_h": GAP_H}
    for name, zones in (("out", ("out", "red")), ("in", ("in",))):
        T = tables(P, D, zone_at, zones)
        pool = {k: np.array([x[0] for x in (C.fwd_h(px, e[0], H) for e in T) if x]) for k, H in HORIZONS.items()}
        l1, l2 = first_tables(P, D, zone_at, zones, W.LIQ_L1), first_tables(P, D, zone_at, zones, W.LIQ_L2)
        reg = {"tables": len(T), "base": stats(px, T), "l1": stats(px, l1, pool, rng), "l2": stats(px, l2, pool, rng)}
        if name == "out":
            def bounced(i):
                return i >= 168 and px[i] / np.nanmin(px[i - 167:i + 1]) - 1 >= BOUNCE
            reg["after_bounce"] = {"what": f"the price {BOUNCE:.0%} or more above its 7-day low", "tables": stats(px, [e for e in T if bounced(e[0])]),
                                   "l1": stats(px, [e for e in l1 if bounced(e[0])]), "l1_other": stats(px, [e for e in l1 if not bounced(e[0])])}
            y26 = C.hidx("2026-01-01T00")
            reg["l1_by_year"] = {"2025": stats(px, [e for e in l1 if e[1] < y26]), "2026": stats(px, [e for e in l1 if e[1] >= y26])}
            reg["l1_list"], reg["l2_list"] = listing(px, l1, zone_at), listing(px, l2, zone_at)
            reg["sensitivity"] = [dict(level=thr, gap_h=gap, **{k: v for k, v in stats(px, first_tables(P, D, zone_at, zones, thr, gap)).items()})
                                  for gap in (24, 72, 168) for thr in (-0.5, -0.75, -1.0, -1.25, -1.5, -2.0)]
        out[name] = reg
    return out


# ---------------------------------------------------------------- our own series
def mapping(rows, P, hs):
    """Their BTC LIQ against our book: the fit, and what their levels are in BTC at the depth of the last 30 days."""
    f = W.fit(rows, P, W.x_btc, "btc_liq")
    depth = np.array([sum(W.dif_btc(rows, h)[1:]) for h in hs if h > hs[-1] - 720])
    q25, q50, q75 = (float(x) for x in np.quantile(depth, [0.25, 0.5, 0.75]))

    def dif_at(L, T):
        r = math.exp((L - f[0]) / f[1])
        return round(-T * (1 - r) / (1 + r))
    at = []
    for j, u in enumerate(P["hours"]):
        d, v = W.dif_btc(rows, int(u) - 1), P["v"]["btc_liq"][j]
        if int(u) - 1 >= W.FIT_FROM and d and np.isfinite(v) and d[0] <= W.DIF_ON + 250:
            at.append({"table": C.hstr(int(u)), "dif": round(d[0]), "ratio": round(d[1] / d[2], 2), "btc_liq": round(float(v), 2)})
    return {"fit": {"a": round(f[0], 3), "b": round(f[1], 3), "sd": round(f[2], 2), "n": f[3], "r": round(f[4], 3)},
            "depth_btc_30d": {"q25": round(q25), "median": round(q50), "q75": round(q75)},
            "dif_at_level": {str(L): {"median_depth": dif_at(L, q50), "thin_q25": dif_at(L, q25), "deep_q75": dif_at(L, q75)} for L in (-0.5, W.LIQ_L1, -1.5, W.LIQ_L2, -3.0)},
            "ratio_at_level": {str(L): round(math.exp((L - f[0]) / f[1]), 2) for L in (-0.5, W.LIQ_L1, -1.5, W.LIQ_L2, -3.0)},
            "tables_near_line": at}


def replay(rows, P, hs, zone_at, DH):
    """The watch's rule (liq_watch.dif_decide) hour by hour over our own series, the estimate as it was knowable (the
    fit and the anchor from the tables up to that hour): the notices it would have given and the episodes."""
    tabs = [int(h) for h in P["hours"]]
    mid = {h: (rows[h]["BTC"].get("mid_last") or rows[h]["BTC"].get("mid")) for h in hs}
    cache, state, notes, eps = {}, {}, [], []
    for h in hs:
        k = bisect.bisect_right(tabs, h + 1) - 1  # the latest table when the report for hour h is written (h + 1 o'clock and 9 minutes)
        U = tabs[k]
        if U not in cache:
            f = W.fit(rows, P, W.x_btc, "btc_liq", upto=U)
            cache[U] = (f, W.offset(rows, P, W.x_btc, "btc_liq", f, U))
        f, off = cache[U]
        d, d1 = W.dif_btc(rows, h), W.dif_btc(rows, h - 1)
        obs = {"dif": d[0], "dif1": d1[0] if d1 else None, "dif_b": d[1], "dif_a": d[2], "e": W.est_at(rows, W.x_btc, f, off, h),
               "e1": W.est_at(rows, W.x_btc, f, off, h - 1), "table": U, "pub_btc_v": P["v"]["btc_liq"][k], "hour": h, "px": mid[h],
               "etf": {"zone": zone_at(h + 1)}, "dif_hist": DH}
        was = bool(state.get("dif_sell"))
        fields, ev = W.dif_decide(state, obs)
        state = fields
        for t in ev:
            notes.append({"report": C.hstr(h + 1), "report_tw": W.tw(h + 1), "px": round(mid[h]), "text": t})
        if fields["dif_sell"] and not was:
            eps.append({"from": C.hstr(fields["dif_since"]), "confirmed": C.hstr(h), "h": h, "px": round(mid[h]), "to": None})
        if eps and eps[-1]["to"] is None:
            ep = eps[-1]
            if fields["dif_sell"]:
                ep.update(min=fields["dif_min"], level=fields["dif_lv"], told=fields["dif_told"])
            else:
                ep["to"] = C.hstr(h)
    for ep in eps:
        h = ep.pop("h")
        for k, H in HORIZONS.items():
            path = [mid[x] for x in range(h + 1, h + H + 1) if x in mid]
            ep[k] = r4(mid[h + H] / mid[h] - 1) if h + H in mid else None
            if k == "72h":
                ep["low_72h"] = r4(min(path) / mid[h] - 1) if h + H in mid else None
    return notes, eps


def main():
    rows = {C.hidx(h): d for h, d in bws.read_hours().items()}
    P = C.ck_pulse()
    D = C.Data()
    zone_at = zone_fn()
    hs = sorted(h for h in rows if h >= W.FIT_FROM and W.dif_btc(rows, h))
    difs = np.array([W.dif_btc(rows, h)[0] for h in hs])
    PX = proxy(P, D, zone_at)
    notes, eps = replay(rows, P, hs, zone_at, PX)
    ck_h = C.hidx(CK_LABEL[0])
    out = {"module": "research/dif_sell_backtest.py", "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
           "rule": {"on": f"bids - asks within 10 % (BTC, Binance spot, the hour's last sample) <= {W.DIF_ON:g} two hours running",
                    "deeper": f"once each when CoinKarma's BTC LIQ reaches {W.LIQ_L1:g} and {W.LIQ_L2:g} during the episode (a published table, or our estimate two hours running)",
                    "off": f"above {W.DIF_OFF:g} two hours running", "quiet": "no notice while the ETFs' 30-day flow is net inflow"},
           "own": {"from": C.hstr(hs[0]), "to": C.hstr(hs[-1]), "hours": len(hs),
                   "hours_at_or_below": {str(int(t)): int((difs <= t).sum()) for t in (-500, -750, -1000, -1250, -1500, -2000)},
                   "quantiles": {str(q): round(float(np.quantile(difs, q))) for q in (0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99)},
                   "check": {"their_label": {"candle_close_utc8": "2026-12-25 19:00", "theirs": CK_LABEL[1],
                                             "ours": round(W.dif_btc(rows, ck_h)[0]) if W.dif_btc(rows, ck_h) else None}},
                   "episodes": eps, "notices": notes},
           "map": mapping(rows, P, hs), "proxy": PX}
    with open(OUT, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    o = PX["out"]
    print(f"own series {out['own']['from']} .. {out['own']['to']}: {len(eps)} episodes, {len(notes)} notices; hours at -1,000 or lower {out['own']['hours_at_or_below']['-1000']}")
    for lv in ("l1", "l2"):
        s = o[lv]
        print(f"ETF net outflow, BTC LIQ <= {PX['levels'][lv]:g}: n {s['n']}; " + "; ".join(
            f"{k} {s[k]['up']}/{s[k]['n']} up, median {s[k]['median']:+.1%}, p {s[k].get('p_up')}" for k in HORIZONS if k in s))
    print("all tables of those periods: " + "; ".join(f"{k} {o['base'][k]['up'] / o['base'][k]['n']:.0%} up, median {o['base'][k]['median']:+.1%}" for k in HORIZONS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
