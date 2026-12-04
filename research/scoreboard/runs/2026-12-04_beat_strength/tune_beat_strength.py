"""Tuning of a `beat_strength` signal (work list M07), on the OPEN tracks only (split.json).

Input: the capture of run 2026-12-01_kick_false_alarms (research/scoreboard/output/tune_kick_fa/<id>.npz): per tick k
(the music at k / 60 s) the analyzer's kick stream `y`, the rise of each band `rise` (dE), the level of each of the
32 bands `level`. Bands, rises and the kick stream do not depend on the changes promoted since (kick decay test,
kick_level, tempo judge): they are measured before any of them.

Truth: beats[].strength of research/truth/tracks/<id>.json, on the main beats outside no-beat stretches, graded as
the scoreboard does (scoreboard.grade_signal, "beats.strength"): the value at the frame of each truth beat,
round(t * 60), correlated with the truth value (Pearson), one number per track, averaged over the tracks.

The check tracks are never read here.

    PY research/scoreboard/runs/2026-12-04_beat_strength/tune_beat_strength.py look
    PY research/scoreboard/runs/2026-12-04_beat_strength/tune_beat_strength.py sweep
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import maximum_filter1d, minimum_filter1d

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE.parent / "2026-12-01_kick_false_alarms"))
from tune_kick_fa import FPS, load as load_capture  # noqa: E402

TRUTH = REPO / "research" / "truth" / "tracks"


def load() -> list:
    data = []
    for d in load_capture():
        truth = json.loads((TRUTH / f"{d['id']}.json").read_text(encoding="utf-8"))
        beats = [b for b in truth["beats"] if b["main"] and not b["no_beat"]]
        d["bt"] = np.array([b["t"] for b in beats])
        d["bs"] = np.array([b["strength"] if b["strength"] is not None else np.nan for b in beats], dtype=float)
        d["bdb"] = np.array([b.get("drum_db", np.nan) for b in beats], dtype=float)
        d["nb"] = [(r["start"], r["end"]) for r in truth["regions"].get("no_beat", [])]
        data.append(d)
    return data


def corr_at_beats(d: dict, est: np.ndarray) -> float:
    """The scoreboard's grade for one track: Pearson correlation of est at the truth beat frames with the truth."""
    n = len(est)
    idx = np.clip(np.round(d["bt"] * FPS).astype(int), 0, n - 1)
    e, v = est[idx], d["bs"]
    k = np.isfinite(v) & np.isfinite(e)
    if k.sum() <= 20 or np.std(e[k]) == 0:
        return np.nan
    return float(np.corrcoef(e[k], v[k])[0, 1])


def score(data: list, est_of) -> tuple:
    per, vals = [], []
    for d in data:
        c = corr_at_beats(d, est_of(d))
        vals.append(c)
        per.append(f"{d['id']}:{'-' if np.isnan(c) else f'{100 * c:.0f}'}")
    return float(np.nanmean(vals)), " ".join(per)


# ---- features per tick (60 a second, song clock); the look-ahead lets a value see a little of the future ----

def db(x: np.ndarray) -> np.ndarray:
    return 10.0 * np.log10(np.maximum(x, 0.0) + 1e-6)


def band_db(d: dict, lo: int = 0, hi: int = 32) -> np.ndarray:
    """Level of bands lo..hi-1 in dB (power of the summed mean magnitudes, as kick_level and loudness do)."""
    return db(d["cap"]["level"][:, lo:hi].astype(float).sum(1))


def flux(d: dict, lo: int = 0, hi: int = 32) -> np.ndarray:
    """Sum of the positive rises of bands lo..hi-1 this tick (an onset strength)."""
    return np.maximum(d["cap"]["rise"][:, lo:hi].astype(float), 0.0).sum(1)


def win_max(x: np.ndarray, half_s: float) -> np.ndarray:
    """Largest value within half_s before and after each tick (the truth looks 60 ms each side)."""
    h = max(0, int(round(half_s * FPS)))
    return maximum_filter1d(x, size=2 * h + 1, mode="nearest")


def excess(x_db: np.ndarray, bed_s: float) -> np.ndarray:
    """How far a level in dB stands above the lowest value within bed_s before and after."""
    w = max(1, int(round(bed_s * FPS)))
    return x_db - minimum_filter1d(x_db, size=2 * w + 1, mode="nearest")


def running_ref(x_db: np.ndarray, fall_db_s: float, hold_s: float = 0.5) -> np.ndarray:
    """Live reference of the loud moments: the level held hold_s, followed upward at once, forgetting fall_db_s a
    second. Stands in for the truth's '95th percentile of the held level', which needs the whole song."""
    held = maximum_filter1d(x_db, size=max(1, int(round(hold_s * FPS))), mode="nearest", origin=0)
    out = np.empty_like(held)
    ref = held[0]
    for k in range(len(held)):
        ref = max(held[k], ref - fall_db_s / FPS)
        out[k] = ref
    return out


def song_ref(x_db: np.ndarray, q: float = 95.0, hold_s: float = 0.5) -> np.ndarray:
    """Whole-song reference, as the truth does (not live: the ceiling of what a live reference can reach)."""
    held = maximum_filter1d(x_db, size=max(1, int(round(hold_s * FPS))), mode="nearest")
    return np.full_like(x_db, np.percentile(held, q))


def mapped(x_db: np.ndarray, ref: np.ndarray, floor_db: float = -28.0, full_db: float = -6.0) -> np.ndarray:
    """The truth's map: dB under the reference, floor_db -> 0, full_db -> 1, clipped."""
    return np.clip((x_db - ref - floor_db) / (full_db - floor_db), 0.0, 1.0)


def look() -> None:
    data = load()
    for d in data:
        s = d["bs"]
        print(f"[{d['id']}] {d['name']:22s} beats {len(s):4d}  truth at 1: {np.mean(s >= 1) * 100:3.0f}%  "
              f"under 0.5: {np.mean(s < 0.5) * 100:3.0f}%  sd {np.std(s):.2f}")


def sweep() -> None:
    data = load()
    rows = []
    for half in (0.0, 0.03, 0.06, 0.1):
        rows.append((f"all bands dB, max +-{half * 1000:.0f} ms", *score(data, lambda d, h=half: win_max(band_db(d), h))))
        rows.append((f"flux all bands, max +-{half * 1000:.0f} ms", *score(data, lambda d, h=half: win_max(flux(d), h))))
        rows.append((f"flux all bands dB, max +-{half * 1000:.0f} ms", *score(data, lambda d, h=half: win_max(db(flux(d)), h))))
        rows.append((f"kick stream, max +-{half * 1000:.0f} ms", *score(data, lambda d, h=half: win_max(d["cap"]["y"].astype(float), h))))
        rows.append((f"kick stream dB, max +-{half * 1000:.0f} ms", *score(data, lambda d, h=half: win_max(db(d["cap"]["y"].astype(float)), h))))
    for lo, hi in ((0, 4), (0, 8), (4, 16), (8, 24), (16, 32), (24, 32)):
        rows.append((f"bands {lo}-{hi - 1} dB, max +-60 ms", *score(data, lambda d, a=lo, b=hi: win_max(band_db(d, a, b), 0.06))))
        rows.append((f"flux bands {lo}-{hi - 1} dB, max +-60 ms", *score(data, lambda d, a=lo, b=hi: win_max(db(flux(d, a, b)), 0.06))))
    for bed in (0.1, 0.25, 0.5, 1.0):
        rows.append((f"excess all bands, bed {bed} s, max +-60 ms", *score(data, lambda d, b=bed: win_max(excess(band_db(d), b), 0.06))))
    rows.sort(key=lambda r: -r[1])
    print("score | rule | track by track")
    for name, m, per in rows:
        print(f"{100 * m:5.1f} | {name:40s} | {per}")


def low_flux_db(d: dict, hi: int = 4) -> np.ndarray:
    return db(flux(d, 0, hi))


def sweep2() -> None:
    """Family 2: the saturating map of the truth, with a whole-song reference (ceiling) and a live one; blends."""
    data = load()
    base = lambda d: win_max(low_flux_db(d), 0.06)
    rows = [("low flux dB +-60 ms (sweep 1 best)", *score(data, base))]
    for floor, full in itertools.product((-40.0, -30.0, -20.0), (-12.0, -6.0, -3.0, 0.0)):
        rows.append((f"song ref, map {floor:.0f}..{full:.0f}", *score(data, lambda d, a=floor, b=full: mapped(base(d), song_ref(base(d)), a, b))))
    for fall, floor, full in itertools.product((0.25, 1.0, 3.0), (-40.0, -30.0, -20.0), (-12.0, -6.0, -3.0)):
        rows.append((f"live ref falls {fall} dB/s, map {floor:.0f}..{full:.0f}",
                     *score(data, lambda d, f=fall, a=floor, b=full: mapped(base(d), running_ref(base(d), f), a, b))))
    for hi in (2, 3, 4, 6):
        for wk in (0.0, 0.5, 1.0):
            rows.append((f"low flux 0-{hi - 1} dB + {wk} x kick stream dB",
                         *score(data, lambda d, h=hi, w=wk: win_max(low_flux_db(d, h), 0.06) + w * win_max(db(d["cap"]["y"].astype(float)), 0.06))))
    for wa in (0.25, 0.5):
        rows.append((f"low flux dB + {wa} x all-band flux dB",
                     *score(data, lambda d, w=wa: base(d) + w * win_max(db(flux(d)), 0.06))))
    rows.sort(key=lambda r: -r[1])
    print("score | rule | track by track")
    for name, m, per in rows[:30]:
        print(f"{100 * m:5.1f} | {name:44s} | {per}")


BIN_DB, LO_DB, N_BINS = 0.5, -60.0, 200     # histogram of heard levels: 0.5 dB bins from -60 dB to +40 dB


def heard_pct(x_db: np.ndarray, q: float, ahead_s: float = 5.0, hold_s: float = 0.5, forget_s: float = 0.0,
              start_db: float | None = None) -> np.ndarray:
    """Live reference: the q-th percentile of the held level heard so far, the look-ahead included (a histogram,
    as live code would keep it). forget_s > 0: older counts fade with that time constant. start_db: a prior count
    standing in for a reference before enough has been heard (None: none)."""
    held = maximum_filter1d(x_db, size=max(1, int(round(hold_s * FPS))), mode="nearest")
    n = len(held)
    bins = np.clip(((held - LO_DB) / BIN_DB).astype(int), 0, N_BINS - 1)
    hist = np.zeros(N_BINS)
    if start_db is not None:
        hist[int(np.clip((start_db - LO_DB) / BIN_DB, 0, N_BINS - 1))] = 60.0      # worth one second of ticks
    out = np.empty(n)
    a = int(round(ahead_s * FPS))
    decay = np.exp(-1.0 / (forget_s * FPS)) if forget_s > 0 else 1.0
    fed = 0
    for k in range(n):
        while fed < min(n, k + a + 1):
            if decay < 1.0:
                hist *= decay
            hist[bins[fed]] += 1.0
            fed += 1
        c = np.cumsum(hist)
        out[k] = LO_DB + BIN_DB * (np.searchsorted(c, q / 100.0 * c[-1]) + 0.5)
    return out


def sweep3() -> None:
    data = load()
    base = lambda d: win_max(low_flux_db(d), 0.06)
    rows = [("song ref, map -20..-3 (ceiling)", *score(data, lambda d: mapped(base(d), song_ref(base(d)), -20.0, -3.0)))]
    for q, ahead, forget in itertools.product((90.0, 95.0, 98.0), (0.0, 5.0), (0.0, 60.0, 180.0)):
        rows.append((f"heard pct {q:.0f}, ahead {ahead:.0f} s, forget {forget:.0f} s, map -20..-3",
                     *score(data, lambda d, a=q, b=ahead, c=forget: mapped(base(d), heard_pct(base(d), a, b, forget_s=c), -20.0, -3.0))))
    rows.sort(key=lambda r: -r[1])
    print("score | rule | track by track")
    for name, m, per in rows:
        print(f"{100 * m:5.1f} | {name:50s} | {per}")


BASE_REC = REPO / "research" / "scoreboard" / "output" / "MultiBandOnsetAudioAnalyzer"


def live_value(d: dict) -> np.ndarray:
    """The best live rule of sweep 3, per tick, not held."""
    x = win_max(low_flux_db(d), 0.06)
    return mapped(x, heard_pct(x, 95.0, 5.0, forget_s=60.0), -20.0, -3.0)


def prod_beats(d: dict) -> np.ndarray:
    """Frames where production's `beat` slot rises (speaker time, the recording of the open tracks)."""
    with np.load(BASE_REC / f"{d['id']}.npz", allow_pickle=True) as z:
        b = np.nan_to_num(z["beat"].astype(float)) > 0
    return np.flatnonzero(b & ~np.concatenate(([False], b[:-1])))


def held(d: dict, v: np.ndarray, early: int, value_at: int = 0) -> np.ndarray:
    """Held from beat to beat: from `early` ticks before each production beat b, the value of v at b + value_at."""
    n = len(v)
    out = np.full(n, np.nan)
    beats = prod_beats(d)
    for i, b in enumerate(beats):
        a = max(0, b - early)
        e = n if i + 1 == len(beats) else max(a, beats[i + 1] - early)
        out[a:e] = v[min(n - 1, b + value_at)]
    return out


def sweep_hold() -> None:
    data = load()
    for d in data:
        d["live"] = live_value(d)
    rows = [("live value, not held", *score(data, lambda d: d["live"]))]
    for early, at in itertools.product((0, 2, 4, 6, 10, 15), (0,)):
        rows.append((f"held, switch {early} ticks before our beat", *score(data, lambda d, e=early, a=at: held(d, d["live"], e, a))))

    def wide(d: dict, half: float) -> np.ndarray:
        x = win_max(low_flux_db(d), half)
        return mapped(x, heard_pct(win_max(low_flux_db(d), 0.06), 95.0, 5.0, forget_s=60.0), -20.0, -3.0)
    for half, early in itertools.product((0.1, 0.15, 0.2), (4, 6)):
        rows.append((f"held, window +-{half * 1000:.0f} ms, switch {early} early", *score(data, lambda d, h=half, e=early: held(d, wide(d, h), e))))
    print("score | rule | track by track")
    for name, m, per in rows:
        print(f"{100 * m:5.1f} | {name:44s} | {per}")
    # how far production's beats sit from the truth beats (ticks), for the hold
    offs = []
    for d in data:
        pb = prod_beats(d) / FPS
        for t in d["bt"]:
            j = np.searchsorted(pb, t)
            cand = [pb[k] - t for k in (j - 1, j) if 0 <= k < len(pb)]
            if cand:
                offs.append(min(cand, key=abs))
    offs = np.array(offs) * 1000
    near = offs[np.abs(offs) < 150]
    print(f"production beat minus truth beat (ms), within 150 ms: median {np.median(near):.0f}, "
          f"p10 {np.percentile(near, 10):.0f}, p90 {np.percentile(near, 90):.0f}; share within 150 ms {len(near) / len(offs) * 100:.0f}%")


def rec(d: dict, slot: str) -> np.ndarray:
    with np.load(BASE_REC / f"{d['id']}.npz", allow_pickle=True) as z:
        return z[slot].astype(float)


def existing() -> None:
    """Production's own slots read as if they were beat_strength (sampled at the truth beats), and how alike the new
    value and kick_level are."""
    data = load()
    rows = [("live value (sweep 3 best)", *score(data, live_value))]
    for slot in ("kick_level", "kick", "loudness", "band_bass"):
        rows.append((f"production {slot}", *score(data, lambda d, s=slot: rec(d, s))))
        rows.append((f"production {slot}, max +-60 ms", *score(data, lambda d, s=slot: win_max(np.nan_to_num(rec(d, s)), 0.06))))
    print("score | rule | track by track")
    for name, m, per in rows:
        print(f"{100 * m:5.1f} | {name:36s} | {per}")
    cs = []
    for d in data:
        v, k = live_value(d), np.nan_to_num(rec(d, "kick_level"))
        n = min(len(v), len(k))
        cs.append(np.corrcoef(v[:n], k[:n])[0, 1])
    print("correlation tick by tick between the live value and production's kick_level: "
          + " ".join(f"{d['id']}:{100 * c:.0f}" for d, c in zip(data, cs)))
    # skipping Another One Bites The Dust, whose truth is constant (99% of its beats at 1)
    for name, f in (("live value", live_value), ("kick_level", lambda d: rec(d, "kick_level"))):
        vals = [corr_at_beats(d, f(d)) for d in data if d["id"] != "13"]
        print(f"{name} without track 13: {100 * np.nanmean(vals):.1f}")


CAND_REC = REPO / "research" / "scoreboard" / "output" / "BeatStrengthAudioAnalyzer"


def moment() -> None:
    """Sweet Child O' Mine: a weak and a strong beat, every quantity of the rule; and what the graded value does."""
    data = load()
    d = [x for x in data if x["id"] == "01"][0]
    xr = low_flux_db(d)
    m = win_max(xr, 0.06)
    ref = heard_pct(m, 95.0, 5.0, forget_s=60.0)
    v = mapped(m, ref, -20.0, -3.0)
    with np.load(CAND_REC / "01.npz", allow_pickle=True) as z:
        live = z["beat_strength"].astype(float)
    picks = [i for i in range(len(d["bt"])) if 25.0 < d["bt"][i] < 70.0]
    weak = [i for i in picks if d["bs"][i] < 0.5][:3]
    strong = [i for i in picks if d["bs"][i] >= 1.0][-3:]
    for i in weak + strong:
        k = int(round(d["bt"][i] * FPS))
        print(f"beat {d['bt'][i]:7.2f} s  truth {d['bs'][i]:.2f} (drum stem {d['bdb'][i]:6.1f} dB under its loud hits)  "
              f"x {xr[k]:6.1f} dB  m {m[k]:6.1f} dB  ref {ref[k]:6.1f} dB  m - ref {m[k] - ref[k]:6.1f}  "
              f"value {v[k]:.2f}  (recorded live: {live[k]:.2f})")
    print("ticks around the beat at", f"{d['bt'][strong[-1]]:.2f} s:")
    k0 = int(round(d["bt"][strong[-1]] * FPS))
    for k in range(k0 - 6, k0 + 7):
        print(f"  {k / FPS:7.3f} s  x {xr[k]:6.1f} dB  m {m[k]:6.1f} dB  value {v[k]:.2f}  live {live[k]:.2f}")
    allv, onb = [], []
    for d in data:
        with np.load(CAND_REC / f"{d['id']}.npz", allow_pickle=True) as z:
            lv = z["beat_strength"].astype(float)
        lv = lv[np.isfinite(lv)]
        allv.append(lv)
    a = np.concatenate(allv)
    print(f"graded value on the open tracks, every tick: at 0 {np.mean(a <= 0) * 100:.0f}%, at 1 {np.mean(a >= 1) * 100:.0f}%, "
          f"median {np.median(a):.2f}")


if __name__ == "__main__":
    {"look": look, "sweep": sweep, "sweep2": sweep2, "sweep3": sweep3, "hold": sweep_hold, "existing": existing,
     "moment": moment}[sys.argv[1]]()
