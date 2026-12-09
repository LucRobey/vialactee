"""Tuning of `beat_strength` second pass (work list M16), on the OPEN tracks only (split.json).

Idea: the low bands also rise on bass and guitar notes, which hold their level; a drum hit dies away. Keep only the
part of the low rise that has died away a little later, as the kick finder's decay test does
(music/BandKickSignals.py, "a kick must die away").

Input: the capture of run 2026-12-01_kick_false_alarms (research/scoreboard/output/tune_kick_fa/<id>.npz), loaded by
run 2026-12-04_beat_strength's tune script, which also holds the grade (correlation at the truth beats) and the live
reference (heard 95th percentile, look-ahead 5 s, fading 60 s). The check tracks are never read here.

    PY research/scoreboard/runs/2026-12-08_beat_strength_decay/tune_decay.py sweep
    PY research/scoreboard/runs/2026-12-08_beat_strength_decay/tune_decay.py moment
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import maximum_filter1d

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-04_beat_strength"))
import tune_beat_strength as tb  # noqa: E402
from tune_beat_strength import FPS, db, heard_pct, load, mapped, score, win_max  # noqa: E402

N_LOW = 4


def low_level(d: dict, hi: int = N_LOW) -> np.ndarray:
    return d["cap"]["level"][:, :hi].astype(float).sum(1)


def low_rise(d: dict, hi: int = N_LOW) -> np.ndarray:
    return np.maximum(d["cap"]["rise"][:, :hi].astype(float), 0.0).sum(1)


def shift(x: np.ndarray, k: int) -> np.ndarray:
    """x(t + k), held at the ends."""
    if k == 0:
        return x.copy()
    out = np.empty_like(x)
    if k > 0:
        out[:-k] = x[k:]
        out[-k:] = x[-1]
    else:
        out[-k:] = x[:k]
        out[:-k] = x[0]
    return out


def died_share(d: dict, after: int, peak_ticks: int = 2, hi: int = N_LOW) -> np.ndarray:
    """Per tick k: how much of the low level at its peak (largest of k..k+peak_ticks) is gone `after` ticks later,
    as a share of that peak: 1 - L(k+after) / P(k), clipped to 0..1."""
    L = low_level(d, hi)
    P = np.maximum.reduce([shift(L, j) for j in range(peak_ticks + 1)])
    return np.clip(1.0 - shift(L, after) / np.maximum(P, 1e-9), 0.0, 1.0)


def rule(d: dict, kind: str, after: int = 9, c: float = 0.3, peak: int = 2, half: float = 0.06,
         floor: float = -20.0, full: float = -3.0, mix: float = 1.0, hi: int = N_LOW) -> np.ndarray:
    """The candidate value per tick (song clock), live reference as in production."""
    r = low_rise(d, hi)
    if kind == "prod":
        x = db(r)
    elif kind == "gate":          # the rise counts only if the low end fell to at most (1 - c) of its peak
        s = died_share(d, after, peak, hi)
        x = db(np.where(s >= c, r, r * (1.0 - mix)))
    elif kind == "soft":          # the rise weighted by the share that died, full weight from share c
        s = died_share(d, after, peak, hi)
        w = np.clip(s / max(c, 1e-6), 0.0, 1.0)
        x = db(r * ((1.0 - mix) + mix * w))
    elif kind == "rshare":        # the share of the RISE (peak minus level just before) gone `after` ticks later
        L = low_level(d, hi)
        P = np.maximum.reduce([shift(L, j) for j in range(peak + 1)])
        pre = shift(L, -1)
        s = np.clip((P - shift(L, after)) / np.maximum(P - pre, 1e-9), 0.0, 1.0)
        w = np.clip(s / max(c, 1e-6), 0.0, 1.0)
        x = db(r * ((1.0 - mix) + mix * w))
    elif kind == "sub":           # minus the part of the rise still there after `after` ticks
        L = low_level(d, hi)
        kept = np.maximum(0.0, shift(L, after) - shift(L, -1))
        x = db(np.maximum(0.0, r - mix * kept))
    else:
        raise ValueError(kind)
    m = win_max(x, half)
    return mapped(m, heard_pct(m, 95.0, 5.0, forget_s=60.0), floor, full)


def sweep() -> None:
    data = load()
    rows = [("production rule (no decay)", *score(data, lambda d: rule(d, "prod")))]
    for after, c in itertools.product((6, 9, 12, 18), (0.1, 0.2, 0.3, 0.5)):
        rows.append((f"gate after {after} ticks, died >= {c}", *score(data, lambda d, a=after, cc=c: rule(d, "gate", a, cc))))
    for after, c in itertools.product((6, 9, 12, 18), (0.2, 0.3, 0.5, 0.8)):
        rows.append((f"soft after {after} ticks, full at {c}", *score(data, lambda d, a=after, cc=c: rule(d, "soft", a, cc))))
    for after, mix in itertools.product((6, 9, 12, 18), (0.5, 1.0)):
        rows.append((f"sub after {after} ticks, x{mix}", *score(data, lambda d, a=after, mm=mix: rule(d, "sub", a, mix=mm))))
    rows.sort(key=lambda r: -r[1])
    print("score | rule | track by track")
    for name, m, per in rows:
        print(f"{100 * m:5.1f} | {name:36s} | {per}")


def sweep2() -> None:
    """Around the best of sweep 1: partial gating (mix), the map, bands, peak width."""
    data = load()
    rows = []
    for kind, after, c, mix in itertools.product(("soft", "rshare"), (4, 6, 9), (0.3, 0.5, 1.0), (0.5, 0.75, 0.9, 1.0)):
        rows.append((f"{kind} after {after}, c {c}, mix {mix}",
                     *score(data, lambda d, k=kind, a=after, cc=c, mm=mix: rule(d, k, a, cc, mix=mm))))
    rows.sort(key=lambda r: -r[1])
    print("score | rule | track by track")
    for name, m, per in rows[:25]:
        print(f"{100 * m:5.1f} | {name:36s} | {per}")


def sweep3(kind: str, after: int, c: float, mix: float) -> None:
    data = load()
    rows = [("base", *score(data, lambda d: rule(d, kind, after, c, mix=mix)))]
    for floor, full in itertools.product((-30.0, -25.0, -20.0, -15.0), (-6.0, -3.0, 0.0)):
        rows.append((f"map {floor}..{full}", *score(data, lambda d, a=floor, b=full: rule(d, kind, after, c, floor=a, full=b, mix=mix))))
    for hi in (3, 5, 6):
        rows.append((f"bands 0-{hi - 1}", *score(data, lambda d, h=hi: rule(d, kind, after, c, mix=mix, hi=h))))
    for peak in (0, 1, 4):
        rows.append((f"peak over {peak} ticks", *score(data, lambda d, p=peak: rule(d, kind, after, c, peak=p, mix=mix))))
    for half in (0.03, 0.1):
        rows.append((f"window +-{half * 1000:.0f} ms", *score(data, lambda d, h=half: rule(d, kind, after, c, half=h, mix=mix))))
    rows.sort(key=lambda r: -r[1])
    print("score | rule | track by track")
    for name, m, per in rows:
        print(f"{100 * m:5.1f} | {name:36s} | {per}")


def without13(kind: str, after: int, c: float, mix: float) -> None:
    data = [d for d in load() if d["id"] != "13"]
    print("without Another One Bites The Dust:")
    print("  production rule", f"{100 * score(data, lambda d: rule(d, 'prod'))[0]:.1f}")
    print("  candidate      ", f"{100 * score(data, lambda d: rule(d, kind, after, c, mix=mix))[0]:.1f}")


def moment(kind: str, after: int, c: float, mix: float) -> None:
    data = load()
    d = [x for x in data if x["id"] == "01"][0]
    r = low_rise(d)
    L = low_level(d)
    s = died_share(d, after)
    v0 = rule(d, "prod")
    v1 = rule(d, kind, after, c, mix=mix)
    rec = tb.REPO / "research" / "scoreboard" / "output" / "DecayBeatStrengthAudioAnalyzer" / "01.npz"
    live = None
    if rec.exists():
        with np.load(rec, allow_pickle=True) as z:
            live = z["beat_strength"].astype(float)
    picks = [i for i in range(len(d["bt"])) if 25.0 < d["bt"][i] < 70.0]
    weak = [i for i in picks if d["bs"][i] < 0.5][:3]
    strong = [i for i in picks if d["bs"][i] >= 1.0][-2:]
    for i in weak + strong:
        k = int(round(d["bt"][i] * FPS))
        j = k - 4 + int(np.argmax(db(r[k - 4:k + 5])))          # the tick of the largest rise in the window
        print(f"beat {d['bt'][i]:7.2f} s truth {d['bs'][i]:.2f} | largest rise at {j / FPS:7.3f} s: "
              f"rise {r[j]:.4f} ({db(r[j:j + 1])[0]:.1f} dB), low level {L[j]:.4f} -> {L[min(len(L) - 1, j + after)]:.4f} "
              f"{after} ticks later, died {s[j]:.2f}, weight {(1 - mix) + mix * min(1.0, s[j] / c):.2f} "
              f"({db(r[j:j + 1] * ((1 - mix) + mix * min(1.0, s[j] / c)))[0]:.1f} dB) | value before {v0[k]:.2f} "
              f"now {v1[k]:.2f}" + ("" if live is None else f" (recorded live: {live[k]:.2f})"))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd in ("sweep", "sweep2"):
        {"sweep": sweep, "sweep2": sweep2}[cmd]()
    else:
        k, a, c, m = sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
        {"sweep3": sweep3, "without13": without13, "moment": moment}[cmd](k, a, c, m)
