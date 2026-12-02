"""Tuning of a `kick_level` signal (work list M06), on the OPEN tracks only (split.json).

Input: the capture of run 2026-12-01_kick_false_alarms (research/scoreboard/output/tune_kick_fa/<id>.npz): per tick k
(the music at k / 60 s) the analyzer's kick stream `y`, the rise of each band `rise`, the level of each band `level`.
The kicks are those of production's kick finder today (the decay test promoted on 2026-12-01), replayed with
`detect_decay` of that run (exact replay, checked there).

Truth: curves.kick_db (20 a second), graded as the scoreboard does: best correlation within +-1 s
(grade.follow_score), on the moments where the two drum separations agree (curves.kick_agree) and the music is
audible, on tracks where they agree on at least a quarter of the audible time.

The check tracks are never read here.

    PY research/scoreboard/runs/2026-12-02_kick_level_envelope/tune_kick_level.py look
    PY research/scoreboard/runs/2026-12-02_kick_level_envelope/tune_kick_level.py sweep
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE.parent / "2026-12-01_kick_false_alarms"))
from tune_kick_fa import FPS, OPEN, detect_decay, load as load_capture  # noqa: E402

TRUTH = REPO / "research" / "truth" / "tracks"


def load() -> list:
    from research.scoreboard.scoreboard import AGREED_MIN_SHARE, SILENT_DB

    data = []
    for d in load_capture():
        with np.load(TRUTH / f"{d['id']}.curves.npz") as z:
            kick_db, agree, loud = z["kick_db"].astype(float), z["kick_agree"], z["loud_db"]
        audible = loud > SILENT_DB
        ok = audible & (agree > 0.5)
        d.update(kick_db=kick_db, ok=ok, graded=bool(ok.sum() >= AGREED_MIN_SHARE * max(1, audible.sum())),
                 kicks=detect_decay(d["cap"], 0.7, 9))
        data.append(d)
    return data


def score(data: list, est_of) -> tuple:
    from research.scoreboard import grade

    res, per, lags = [], [], []
    for d in data:
        if not d["graded"]:
            continue
        r = grade.follow_score(est_of(d), FPS, d["kick_db"], 20.0, d["ok"])
        res.append(r["corr"])
        lags.append(r["lag_ms"])
        per.append(f"{d['id']}:{100 * r['corr']:.0f}")
    return float(np.mean(res)), float(np.median(lags)), " ".join(per)


# ---- candidate rules: each returns a value per tick (60 a second), at speaker time ----

def low_db(d: dict, n_bands: int = 3) -> np.ndarray:
    """Level of the n lowest bands in dB."""
    return 10.0 * np.log10(d["cap"]["level"][:, :n_bands].astype(float).sum(1) + 1e-6)


def stand_in(d: dict) -> np.ndarray:
    """The scoreboard's stand-in, approximately: the lowest band in dB (16-band record; here the lowest of 32)."""
    return low_db(d, 1)


def envelope(d: dict, fall_db_s: float, floor_db: float, source: str = "low", n_bands: int = 3,
             hold_s: float = 0.0) -> np.ndarray:
    """At each kick, jump to its loudness in dB; then fall by fall_db_s dB a second (after hold_s), never under
    (the song's running reference - floor_db). Loudness of a kick: the level of the n lowest bands at the hit (`low`)
    or the kick stream at the peak in dB (`stream`)."""
    n = len(d["cap"]["y"])
    lvl = low_db(d, n_bands)
    y = d["cap"]["y"].astype(float)
    out = np.empty(n)
    cur, since = -1e9, 1e9
    ref = None
    kicks = set(int(k) for k in d["kicks"])
    for k in range(n):
        if k in kicks:
            v = max(lvl[k], lvl[min(n - 1, k + 1)]) if source == "low" else 10.0 * np.log10(y[k] + 1e-6)
            ref = v if ref is None else max(v, ref - 0.0)          # loudest kick so far (never falls)
            cur, since = v, 0.0
        else:
            since += 1.0 / FPS
            if since > hold_s:
                cur -= fall_db_s / FPS
        base = (ref - floor_db) if ref is not None else -60.0
        out[k] = max(cur, base)
    return out


def gated(d: dict, window_s: float, floor_db: float, n_bands: int = 3) -> np.ndarray:
    """The low level in dB, but only within window_s after a kick; elsewhere a floor under the loudest kick."""
    n = len(d["cap"]["y"])
    lvl = low_db(d, n_bands)
    on = np.zeros(n, dtype=bool)
    w = int(round(window_s * FPS))
    for k in d["kicks"]:
        on[k:k + w + 1] = True
    ref = np.maximum.accumulate(np.where(on, lvl, -1e9))
    return np.where(on, lvl, ref - floor_db)


def excess(d: dict, window_s: float, n_bands: int = 3, centred: bool = True) -> np.ndarray:
    """How far the low level stands above its bed: low dB minus its minimum over a window (centred on the tick when
    `centred`, the look-ahead allows it; else the window_s just before)."""
    from scipy.ndimage import minimum_filter1d

    lvl = low_db(d, n_bands)
    w = max(1, int(round(window_s * FPS)))
    if centred:
        bed = minimum_filter1d(lvl, size=2 * w + 1, mode="nearest")
    else:
        bed = minimum_filter1d(lvl, size=w + 1, mode="nearest", origin=w // 2)
    return lvl - bed


def excess_plus(d: dict, window_s: float, fall_db_s: float, floor_db: float, weight: float) -> np.ndarray:
    """Blend: the excess above the bed, plus `weight` times the kick envelope (both in dB)."""
    return excess(d, window_s) + weight * envelope(d, fall_db_s, floor_db)


def look() -> None:
    data = load()
    for d in data:
        print(f"[{d['id']}] {d['name']:22s} graded {d['graded']}, agreed share of audible {d['ok'].mean() * 100:.0f}%, "
              f"kicks {len(d['kicks'])}")
    d = [x for x in data if x["id"] == "13"][0]
    print("Another One Bites The Dust, 60.0 to 61.5 s, 20 a second: truth kick_db (agreed?) | low 3 bands dB")
    lvl = low_db(d)
    for j in range(1200, 1230):
        print(f"  {j / 20:6.2f} s  {d['kick_db'][j]:6.1f} {'*' if d['ok'][j] else ' '} | {lvl[j * 3]:6.1f}"
              f"{'  KICK' if any(abs(k - j * 3) <= 1 for k in d['kicks']) else ''}")


def sweep() -> None:
    data = load()
    rows = [("stand-in: lowest band dB", *score(data, stand_in))]
    for nb in (1, 2, 3, 4, 6):
        rows.append((f"low {nb} bands dB", *score(data, lambda d, nb=nb: low_db(d, nb))))
    for fall, floor, src in itertools.product((40.0, 100.0, 150.0, 200.0, 300.0, 400.0), (30.0, 45.0, 60.0), ("low", "stream")):
        rows.append((f"envelope {src} fall {fall:.0f} dB/s floor {floor:.0f}",
                     *score(data, lambda d, f=fall, fl=floor, s=src: envelope(d, f, fl, s))))
    for win, floor in itertools.product((0.1, 0.15, 0.2, 0.3), (15.0, 25.0, 40.0)):
        rows.append((f"gated {win:.2f} s floor {floor:.0f}", *score(data, lambda d, w=win, fl=floor: gated(d, w, fl))))
    rows.sort(key=lambda r: -r[1])
    print("score  lag ms | rule | track by track")
    for name, m, lag, per in rows[:30]:
        print(f"{100 * m:5.1f} {lag:6.0f} | {name:38s} | {per}")


def envelope2(d: dict, fast_db_s: float, knee_db: float, slow_db_s: float, floor_db: float) -> np.ndarray:
    """Two-speed fall: fast_db_s until knee_db under the hit, then slow_db_s, never under (loudest kick - floor_db)."""
    n = len(d["cap"]["y"])
    lvl = low_db(d)
    out = np.empty(n)
    cur, hit, ref = -1e9, -1e9, None
    kicks = set(int(k) for k in d["kicks"])
    for k in range(n):
        if k in kicks:
            hit = cur = max(lvl[k], lvl[min(n - 1, k + 1)])
            ref = hit if ref is None else max(ref, hit)
        else:
            cur -= (fast_db_s if cur > hit - knee_db else slow_db_s) / FPS
        out[k] = max(cur, (ref - floor_db) if ref is not None else -60.0)
    return out


def sweep3() -> None:
    data = load()
    rows = [("envelope 200 dB/s floor 60", *score(data, lambda d: envelope(d, 200.0, 60.0)))]
    for fast, knee, slow, floor in itertools.product((200.0, 300.0, 400.0), (15.0, 25.0, 35.0), (30.0, 60.0, 100.0), (45.0, 60.0)):
        rows.append((f"two-speed {fast:.0f} to -{knee:.0f} dB, then {slow:.0f}, floor {floor:.0f}",
                     *score(data, lambda d, a=fast, b=knee, c=slow, e=floor: envelope2(d, a, b, c, e))))
    rows.sort(key=lambda r: -r[1])
    print("score  lag ms | rule | track by track")
    for name, m, lag, per in rows[:20]:
        print(f"{100 * m:5.1f} {lag:6.0f} | {name:44s} | {per}")


def final(d: dict, ref_fall_db_s: float = 0.5, bed_s: float = 0.25, fall_db_s: float = 200.0, floor_db: float = 60.0,
          weight: float = 0.5, span_db: float = 30.0) -> np.ndarray:
    """The candidate's formula, tick by tick as live, with its scale to 0..1:
        excess = L(k) - min of L over k - bed_s .. k + bed_s
        env    = at a kick max(L(k), L(k+1)); else falls fall_db_s a second; never under ref - floor_db
        ref    = loudest kick heard, falling ref_fall_db_s a second when no louder kick comes
        value  = clip((excess + weight * (env - (ref - floor_db))) / (span_db + weight * floor_db), 0, 1)"""
    from scipy.ndimage import minimum_filter1d

    lvl = low_db(d)
    n = len(lvl)
    w = int(round(bed_s * FPS))
    exc = lvl - minimum_filter1d(lvl, size=2 * w + 1, mode="nearest")
    kicks = set(int(k) for k in d["kicks"])
    out = np.empty(n)
    cur, ref = -1e9, None
    for k in range(n):
        if ref is not None:
            ref -= ref_fall_db_s / FPS
        if k in kicks:
            cur = max(lvl[k], lvl[min(n - 1, k + 1)])
            ref = cur if ref is None else max(ref, cur)
        else:
            cur -= fall_db_s / FPS
        if ref is None:
            env_above = 0.0
        else:
            env_above = max(cur, ref - floor_db) - (ref - floor_db)
        out[k] = min(1.0, max(0.0, (exc[k] + weight * env_above) / (span_db + weight * floor_db)))
    return out


def sweep_final() -> None:
    data = load()
    rows = [("blend, unscaled (sweep2)", *score(data, lambda d: excess_plus(d, 0.25, 200.0, 60.0, 0.5)))]
    for rf in (0.0, 0.25, 0.5, 1.0):
        rows.append((f"final, ref falls {rf} dB/s", *score(data, lambda d, r=rf: final(d, r))))
    for name, m, lag, per in rows:
        print(f"{100 * m:5.1f} {lag:6.0f} | {name:30s} | {per}")
    v = np.concatenate([final(d) for d in data])
    print(f"value: share at 0 {np.mean(v <= 0) * 100:.1f}%, at 1 {np.mean(v >= 1) * 100:.2f}%, median {np.median(v):.2f}")


def moment() -> None:
    """Another One Bites The Dust around the kick at 60.30 s: every quantity of `final`, tick by tick."""
    from scipy.ndimage import minimum_filter1d

    d = [x for x in load() if x["id"] == "13"][0]
    lvl = low_db(d)
    bed = minimum_filter1d(lvl, size=31, mode="nearest")
    v = final(d)
    kicks = set(int(k) for k in d["kicks"])
    for k in range(3615, 3640, 3):
        print(f"{k / FPS:6.3f} s  L {lvl[k]:5.1f}  bed {bed[k]:5.1f}  excess {lvl[k] - bed[k]:5.1f}  value {v[k]:.3f}"
              f"  truth {d['kick_db'][k // 3]:6.1f}{'  KICK' if k in kicks or k - 1 in kicks or k - 2 in kicks else ''}")


def sweep2() -> None:
    """Family 2: the level above its own bed, alone and blended with the kick envelope."""
    data = load()
    rows = [("stand-in: lowest band dB", *score(data, stand_in)),
            ("envelope 200 dB/s floor 60 (best of sweep)", *score(data, lambda d: envelope(d, 200.0, 60.0)))]
    for win, nb, c in itertools.product((0.15, 0.25, 0.4, 0.6, 1.0), (1, 2, 3, 4), (True, False)):
        rows.append((f"excess {win:.2f} s, {nb} bands, {'centred' if c else 'before'}",
                     *score(data, lambda d, w=win, n=nb, cc=c: excess(d, w, n, cc))))
    for win, wt in itertools.product((0.25, 0.4, 0.6), (0.25, 0.5, 1.0)):
        rows.append((f"excess {win:.2f} s + {wt} x envelope", *score(data, lambda d, w=win, x=wt: excess_plus(d, w, 200.0, 60.0, x))))
    rows.sort(key=lambda r: -r[1])
    print("score  lag ms | rule | track by track")
    for name, m, lag, per in rows[:30]:
        print(f"{100 * m:5.1f} {lag:6.0f} | {name:42s} | {per}")


if __name__ == "__main__":
    {"look": look, "sweep": sweep, "sweep2": sweep2, "sweep3": sweep3, "sweep_final": sweep_final, "moment": moment}[sys.argv[1]]()
