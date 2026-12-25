#!/usr/bin/env python3
"""The hourly watch replayed over the past: research/liq_watch.py's main() run as it would have run at each hour,
with the clock set to that hour, the data cut to what was in the repo then, and the state chained from run to run.
For checking a change to the watch before it goes live: every state change it would have announced is printed, and
with --real the first line of each run is compared with the report that was really committed.

    python3 research/liq_watch_replay.py 2026-12-05T00 2026-12-25T13 [--real reports.json] [--show-last]

The two hours are UTC, the hours of the first and last report. --real: a JSON list of [commit, text] of past
research/liq_watch_latest.txt versions (from a clone deep enough: `git log --format=%H -- research/liq_watch_latest.txt`
and `git show <commit>:research/liq_watch_latest.txt`); a run with a real report uses that report's own minute and
table. The first run starts without a state (【初始化】), so begin a day before the hours that matter.

What is cut: the spot books (hours before the report's), CoinKarma's tables (up to the one the real report used, or
up to the report's hour), the other venues' rows and OKX's closes (the hour in progress has no close). What is not:
the ETF flows (cut by date only: a figure that arrived late is taken as on time), Bitfinex (today's values in every
run) and the backtest files the texts quote. So the first lines can be compared, the Bitfinex and ETF lines cannot.
2026-12-25, before the sell-side notices went live: 494 hours from 12-05, 382 of 385 first lines identical to the
committed ones, the other three being the new notices."""
import argparse
import contextlib
import datetime as dt
import io
import json
import os
import re
import sys
import tempfile
import time
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import binance_spot_ws as bws  # noqa: E402
import ck_liq as C  # noqa: E402
import liq_watch as W  # noqa: E402


def real_reports(path, year):
    """{report hour: (the report's time, its table's update hour, its lines)} from a --real file."""
    out = {}
    for _, txt in json.load(open(path)):
        ls = txt.splitlines()
        m = re.match(r"LIQ 監看 (\d+)/(\d+) (\d+):(\d+)", ls[2]) if len(ls) > 2 else None
        tab = re.search(r"CoinKarma 公布（(\d+)/(\d+) (\d+):00）", txt)
        if not m or not tab:
            continue
        t = dt.datetime(year, int(m[1]), int(m[2]), int(m[3]), int(m[4]), tzinfo=dt.timezone.utc) - W.UTC8
        u = dt.datetime(year, int(tab[1]), int(tab[2]), int(tab[3])) - W.UTC8
        out[C.hidx(t.strftime("%Y-%m-%dT%H"))] = (t, C.hidx(u.strftime("%Y-%m-%dT%H")), ls)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("start")
    ap.add_argument("end")
    ap.add_argument("--real", help="JSON list of [commit, text] of the reports that were committed")
    ap.add_argument("--show-last", action="store_true", help="print the last run's whole report")
    a = ap.parse_args()
    h0, h1 = C.hidx(a.start), C.hidx(a.end)
    real = real_reports(a.real, int(a.start[:4])) if a.real else {}
    all_h, all_p, all_l = bws.read_hours(), C.ck_pulse(), W.live_rows()
    fake = {}

    class Clock(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return fake["now"]

    def pulse():
        keep = [k for k, u in enumerate(all_p["hours"]) if int(u) <= fake["umax"]]
        return {"hours": all_p["hours"][keep], "v": {k: v[keep] for k, v in all_p["v"].items()}, "st": {k: [s[i] for i in keep] for k, s in all_p["st"].items()}}

    def live():
        out = {h: d for h, d in all_l.items() if h < fake["hn"]}
        if fake["hn"] in all_l:  # the hour in progress: the venues' books are there, its close is not
            out[fake["hn"]] = {k: r for k, r in all_l[fake["hn"]].items() if k != "px:BTC"}
        return out

    W.dt = types.SimpleNamespace(datetime=Clock, date=dt.date, time=dt.time, timedelta=dt.timedelta, timezone=dt.timezone)
    W.bws = types.SimpleNamespace(read_hours=lambda: {h: d for h, d in all_h.items() if C.hidx(h) < fake["hn"]})
    W.C = types.SimpleNamespace(**{k: getattr(C, k) for k in dir(C) if not k.startswith("__")})
    W.C.ck_pulse = pulse
    W.live_rows = live
    W.STATE = os.path.join(tempfile.mkdtemp(prefix="liq_replay_"), "state.json")
    sys.argv = ["liq_watch.py"]
    same = diff = faults = 0
    changes, out, t0 = [], [], time.time()
    for hn in range(h0, h1 + 1):
        if hn in real:
            now, umax, rl = real[hn]
        else:
            now = dt.datetime.combine(dt.date.fromordinal(C.EPOCH + hn // 24), dt.time(hn % 24, 9, 30), dt.timezone.utc)
            umax, rl = hn, None
        fake.update(now=now, hn=hn, umax=umax)
        buf, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                W.main()
        except Exception as exc:  # noqa: BLE001  (the point of a replay is to find these)
            faults += 1
            print(f"!! {C.hstr(hn)} raised {type(exc).__name__}: {exc}")
            continue
        if err.getvalue().strip():
            faults += 1
            print(f"!! {C.hstr(hn)} stderr: {err.getvalue().strip()[:300]}")
        out = buf.getvalue().splitlines()
        when = (now + W.UTC8).strftime("%m/%d %H:%M")
        if out[0].startswith("【狀態改變】"):
            changes.append((when, out[0]))
        if rl is not None:
            if out[0] == rl[0]:
                same += 1
            else:
                diff += 1
                print(f"-- {when} differs\n   committed: {rl[0][:300]}\n   replayed : {out[0][:300]}")
    print(f"\n{h1 - h0 + 1} runs in {time.time() - t0:.0f} s; faults {faults}" + (f"; against the committed reports: {same} first lines identical, {diff} different" if real else ""))
    print("\nstate changes in the replay (UTC+8):")
    for when, head in changes:
        print(when, head)
    if a.show_last and out:
        print("\nthe last run's report:\n" + "\n".join(out))
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
