"""Tuning of `beat` on the doubled slow songs (work list M20), on the OPEN tracks only (split.json).

Inputs (all on the song clock, 60 ticks a second, tick k = the music at k / 60 s):
- production's beats: the `beat` slot recorded by the scoreboard for the main analyzer
  (output/MultiBandOnsetAudioAnalyzer/<id>.npz, speaker time), loaded by run 2026-12-04_beat_lookahead's tune script,
  which also holds the grade (`score_track`: rising edges, no-beat stretches dropped, 50 ms, checked truth);
- the rise of the 32 bands per arrival tick (output/tune_beat/<id>.npz, capture of that run);
- the octave judge's "half" flag per arrival tick and the bass chroma (output/tune_rhythm/<id>.npz and <id>_bass.npy,
  capture of run 2026-12-08_bpm_harmonic_rhythm).

The check tracks are never read here.

    PY research/scoreboard/runs/2026-12-09_slow_beats/tune_slow.py look
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE.parent / "2026-12-04_beat_lookahead"))
import tune_beat as tb  # noqa: E402
from tune_beat import FPS, score_track  # noqa: E402

RHYTHM = REPO / "research" / "scoreboard" / "output" / "tune_rhythm"


def load() -> list:
    data = tb.load()
    for d in data:
        with np.load(RHYTHM / f"{d['id']}.npz") as z:
            d["half"] = z["half"].astype(bool)
            d["rbpm"] = z["bpm"].astype(float)
        d["bass"] = np.load(RHYTHM / f"{d['id']}_bass.npy").astype(float)
    return data


def f1(d: dict, times: np.ndarray) -> dict:
    return score_track(d, np.asarray(times, dtype=float))


def every_other(times: np.ndarray, parity: int) -> np.ndarray:
    return times[parity::2]


def look() -> None:
    data = load()
    for d in data:
        p = d["prod"]
        r = f1(d, p)
        ra, rb = f1(d, every_other(p, 0)), f1(d, every_other(p, 1))
        tb_ = np.nanmedian(d["bpm_t"])
        ours = 60.0 / np.median(np.diff(p))
        print(f"[{d['id']}] {d['name']:22s} truth {tb_:5.1f} bpm  our beats {ours:5.1f} bpm  judge half {100 * d['half'].mean():3.0f}%  "
              f"F1 {100 * r['f1']:3.0f} (found {100 * r['found']:3.0f} right {100 * r['right']:3.0f})  "
              f"every other beat: {100 * ra['f1']:3.0f} / {100 * rb['f1']:3.0f}")


BANDS = {"low 0-3": (0, 4), "lowmid 4-9": (4, 10), "mid 10-19": (10, 20), "high 20-31": (20, 32), "all": (0, 32)}


def beat_feature(d: dict, times: np.ndarray, lo: int, hi: int, half_w: int = 3) -> np.ndarray:
    """Per beat: the largest summed rise of bands lo..hi-1 within half_w ticks of the beat."""
    r = d["cap"]["rise"][:, lo:hi].sum(1)
    n = len(r)
    out = np.zeros(len(times))
    for i, t in enumerate(times):
        k = int(round(t * FPS))
        a, b = max(0, k - half_w), min(n, k + half_w + 1)
        out[i] = r[a:b].max() if b > a else 0.0
    return out


def bass_change(d: dict, times: np.ndarray) -> np.ndarray:
    """Per beat i: how much the bass notes change from the piece before beat i to the piece after it (cosine), as
    run 2026-12-08_bpm_harmonic_rhythm measured it (pieces start 15% of a beat before each beat)."""
    q = d["bass"]
    n = len(q)
    k = np.round(times * FPS).astype(int)
    out = np.full(len(times), np.nan)
    for i in range(1, len(k) - 1):
        g0, g1 = k[i] - k[i - 1], k[i + 1] - k[i]
        a0, a1 = k[i - 1] - int(0.15 * g0), k[i] - int(0.15 * g0)
        b1 = k[i + 1] - int(0.15 * g1)
        if a0 < 0 or b1 > n or a1 <= a0 or b1 <= a1:
            continue
        A, B = q[a0:a1].mean(0), q[a1:b1].mean(0)
        out[i] = 1.0 - float(A @ B) / (np.linalg.norm(A) * np.linalg.norm(B) + 1e-12)
    return out


def parities() -> None:
    """For each open song: the mean of each feature on the even and on the odd beats of production, the parity that
    holds the truth (oracle, from the grade), and the ratio weaker / stronger."""
    data = load()
    for d in data:
        p = d["prod"]
        good = int(np.argmax([f1(d, every_other(p, j))["f1"] for j in (0, 1)]))
        line = f"[{d['id']}] {d['name'][:14]:14s} right half: {'even' if good == 0 else 'odd '} |"
        for name, (lo, hi) in BANDS.items():
            v = np.log10(beat_feature(d, p, lo, hi) + 1e-3)
            e, o = v[0::2].mean(), v[1::2].mean()
            line += f" {name} {e:5.2f}/{o:5.2f}"
        c = bass_change(d, p)
        e, o = np.nanmean(c[0::2]), np.nanmean(c[1::2])
        line += f" | bass change at beat {e:.3f}/{o:.3f} ratio {min(e, o) / max(e, o):.2f}"
        print(line)


def running(x: np.ndarray, tau_s: float) -> np.ndarray:
    """Exponential running mean per tick (causal), time constant tau_s."""
    a = 1.0 / (tau_s * FPS)
    out = np.empty(len(x))
    m = float(x[0])
    for k, v in enumerate(x):
        m += a * (float(v) - m)
        out[k] = m
    return out


def halved(d: dict, half_on: np.ndarray, band=(20, 32), beats_tau: float = 16.0, min_bpm: float = 140.0,
           oracle_parity: bool = False) -> np.ndarray:
    """Production's beats; where `half_on` (per song tick) holds and our beats run at min_bpm or more, keep only the
    half of the beats (by their index) whose running mean of log high-band rise is larger. The running means are kept
    on every beat (time constant: beats_tau beats of each half)."""
    p = d["prod"]
    feat = np.log10(beat_feature(d, p, *band) + 1e-3)
    m = [None, None]
    a = 1.0 / beats_tau
    out = []
    good_oracle = int(np.argmax([f1(d, every_other(p, j))["f1"] for j in (0, 1)])) if oracle_parity else 0
    n = len(half_on)
    for i, t in enumerate(p):
        j = i % 2
        m[j] = feat[i] if m[j] is None else m[j] + a * (feat[i] - m[j])
        gap = p[i] - p[i - 1] if i > 0 else 1.0
        fast = 60.0 / max(gap, 1e-3) >= min_bpm
        k = min(n - 1, int(round(t * FPS)))
        if half_on[k] and fast and m[0] is not None and m[1] is not None:
            keep = good_oracle if oracle_parity else (0 if m[0] >= m[1] else 1)
            if j != keep:
                continue
        out.append(t)
    return np.array(out)


def bass_parity_avg(d: dict, tau_s: float = 30.0, win_s: float = 10.0) -> np.ndarray:
    """Per tick: the running mean (tau_s) of the bass change parity P = weaker / stronger of the mean change at even
    and odd beats, over the beats of the last win_s seconds (our beats), updated at each beat."""
    p = d["prod"]
    c = bass_change(d, p)
    n = d["n"]
    out = np.full(n, np.nan)
    A = None
    last_k = 0
    for i in range(len(p)):
        sel = (p > p[i] - win_s) & (p <= p[i])
        idx = np.flatnonzero(sel)
        cc = c[idx]
        e, o = np.nanmean(cc[idx % 2 == 0]) if np.any(idx % 2 == 0) else np.nan, np.nanmean(cc[idx % 2 == 1]) if np.any(idx % 2 == 1) else np.nan
        k = min(n - 1, int(round(p[i] * FPS)))
        if np.isfinite(e) and np.isfinite(o) and max(e, o) > 0:
            P = min(e, o) / max(e, o)
            dt = (p[i] - p[i - 1]) if i > 0 else 0.0
            A = P if A is None else A + min(1.0, dt / tau_s) * (P - A)
        out[last_k:k + 1] = np.nan if A is None else A
        last_k = k + 1
    out[last_k:] = np.nan if A is None else A
    return out


def replay() -> None:
    data = load()
    rows = []

    def run(label, f):
        rs = [f1(d, f(d)) for d in data]
        m = 100 * np.mean([r["f1"] for r in rs])
        rows.append((m, label, " ".join(f"{d['id']}:{100 * r['f1']:.0f}" for d, r in zip(data, rs))))

    run("production", lambda d: d["prod"])
    run("judge half, oracle parity", lambda d: halved(d, d["half"], oracle_parity=True))
    for band in ((20, 32), (10, 32), (16, 32), (24, 32)):
        for tau in (8.0, 16.0, 32.0):
            run(f"judge half, parity by bands {band[0]}-{band[1] - 1}, {tau:.0f} beats", lambda d, b=band, t=tau: halved(d, d["half"], b, t))
    for tau in (5.0, 15.0, 30.0):
        for thr in (0.3, 0.5, 0.7):
            run(f"judge half averaged {tau:.0f} s > {thr}", lambda d, t=tau, h=thr: halved(d, running(d["half"].astype(float), t) > h))
    for thr in (0.65, 0.70, 0.75):
        run(f"judge half (avg 15 s > 0.5) and bass parity >= {thr}",
            lambda d, h=thr: halved(d, (running(d["half"].astype(float), 15.0) > 0.5) & (np.nan_to_num(bass_parity_avg(d)) >= h)))
    rows.sort(key=lambda r: -r[0])
    for m, label, per in rows:
        print(f"{m:5.1f} | {label:58s} | {per}")


def bass_look() -> None:
    data = load()
    for d in data:
        A = bass_parity_avg(d)
        h = running(d["half"].astype(float), 15.0) > 0.5
        sel = h & np.isfinite(A)
        print(f"[{d['id']}] {d['name'][:16]:16s} bass parity while halved: median {np.nanmedian(A[sel]) if sel.any() else float('nan'):.2f}  "
              f"p10 {np.nanpercentile(A[sel], 10) if sel.any() else float('nan'):.2f}  p90 {np.nanpercentile(A[sel], 90) if sel.any() else float('nan'):.2f}  "
              f"(halved {100 * h.mean():.0f}% of the song)")


def moment(track: str = "11", t0: float = 60.0) -> None:
    """A few beats of one song through the kept rule (judge share over 15 s > 0.5, bands 20-31, 16 beats)."""
    d = [x for x in load() if x["id"] == track][0]
    p = d["prod"]
    H = running(d["half"].astype(float), 15.0)
    raw = beat_feature(d, p, 20, 32)
    feat = np.log10(raw + 1e-3)
    m = [None, None]
    tt = d["bt"]
    for i, t in enumerate(p):
        j = i % 2
        m[j] = feat[i] if m[j] is None else m[j] + (feat[i] - m[j]) / 16.0
        if t0 <= t < t0 + 3.0:
            k = int(round(t * FPS))
            keep = 0 if m[0] >= m[1] else 1
            near = np.min(np.abs(tt - t)) * 1000
            played = not (H[k] > 0.5 and j != keep)
            print(f"beat {i} at {t:7.3f} s  half {j}  high rise {raw[i]:8.1f} (log {feat[i]:.2f})  M0 {m[0]:.2f} M1 {m[1]:.2f}  "
                  f"H {H[k]:.2f}  -> {'played' if played else 'left out'}  (nearest truth beat {near:.0f} ms)")
    for d2 in load():
        h = running(d2["half"].astype(float), 15.0) > 0.5
        print(f"[{d2['id']}] {d2['name'][:18]:18s} judged doubled (H > 0.5) {100 * h.mean():3.0f}% of the song")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "moment":
        moment(*sys.argv[2:3])
    else:
        {"look": look, "parities": parities, "replay": replay, "bass_look": bass_look}[cmd]()
