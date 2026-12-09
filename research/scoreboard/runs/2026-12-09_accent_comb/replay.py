"""Offline replay of the tempo choice with different combs, on the OPEN tracks only (recording of record.py).

Every 0.5 s of arrival time, the last 300 onset values are faded, centred and scaled as production does; a scout over
production's 100 tempo classes (with the 125 BPM preference) and a judge between half, same and double pick a tempo,
as production does but without memory (no lock, no octave inertia). The tempo is then optionally halved by the M08
rule (B >= 140 and p_plain(B/2) > 0.55 p_plain(B), production's comb). The score is the grader's tempo rule: at each
checked main truth beat, the tempo read on the tick of that beat (held from the last replayed window) is right when
within 4%.

    PY research/scoreboard/runs/2026-12-09_accent_comb/replay.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
from music.comb_kernels import build_dense_phase_bank  # noqa: E402

REC = REPO / "research" / "scoreboard" / "output" / "accent_comb"
split = json.loads((REPO / "research/scoreboard/split.json").read_text(encoding="utf-8"))
PROF = json.loads((HERE / "profile.json").read_text(encoding="utf-8"))
M, FPS, STEP = 300, 60.0, 30
decay = np.exp(-1.5 * (1.0 - np.arange(M) / (M - 1.0)))
grid = np.linspace(0.0, 1.0, 100, endpoint=False)
cls_bpm = [int(round(60 * 2 ** c if 60 * 2 ** c >= 90 else 120 * 2 ** c)) for c in grid]


def prior(b):
    return 0.5 + 0.5 * math.exp(-0.5 * ((b - 125.0) / 40.0) ** 2)


def profile_bank(bpm, prof, beats_per_period):
    """Rows = phase offsets over one period (beats_per_period beats); value = profile interpolated at the position."""
    tau = 60.0 * FPS / bpm * beats_per_period
    P = np.asarray(prof, dtype=float)
    L = len(P)
    rows = max(1, int(math.ceil(tau)))
    idx = np.arange(M, dtype=float) - (M - 1.0)
    phi = ((idx[None, :] + np.arange(rows)[:, None]) % tau) / tau * L
    i0 = np.floor(phi).astype(int) % L
    f = phi - np.floor(phi)
    v = P[i0] * (1 - f) + P[(i0 + 1) % L] * f
    v -= v.mean(axis=1, keepdims=True)
    v /= np.sqrt((v ** 2).sum(axis=1, keepdims=True)) + 1e-9
    return v.astype(np.float32)


def sharpen(prof, g):
    p = np.asarray(prof, dtype=float)
    return list(p ** g)


COMBS = {
    "plain": lambda b: build_dense_phase_bank(float(b), FPS, M, "triangular", 0.10).astype(np.float32),
    "beat profile": lambda b: profile_bank(b, PROF["beat"], 1),
    "beat profile^2": lambda b: profile_bank(b, sharpen(PROF["beat"], 2.0), 1),
    "bar profile": lambda b: profile_bank(b, PROF["bar"], 4),
    "bar profile^2": lambda b: profile_bank(b, sharpen(PROF["bar"], 2.0), 4),
}
_cache = {}


def bank(kind, b):
    key = (kind, b)
    if key not in _cache:
        _cache[key] = COMBS[kind](b)
    return _cache[key]


def match(kind, b, y):
    b = int(round(b))
    if not 60 <= b <= 200:
        return -1.0
    return float(np.max(bank(kind, b) @ y))


def choose(kind, y):
    best, bc = -9.0, 0
    for i, b in enumerate(cls_bpm):
        s = match(kind, b, y) * prior(b)
        if s > best:
            best, bc = s, i
    base = 60.0 * 2 ** grid[bc]
    bj, bb = -9.0, base
    for m in (0.5, 1.0, 2.0):
        c = base * m
        if 60 <= c <= 200:
            s = match(kind, c, y) * prior(c)
            if s > bj:
                bj, bb = s, c
    return bb


def score(tid, kind, halve):
    z = np.load(REC / f"{tid}.npz")
    yall = z["y"]
    n = len(yall)
    est = np.zeros(n)
    cur = 120.0
    for k in range(M, n, STEP):
        y = yall[k - M:k] * decay
        if np.sqrt(np.mean(yall[k - M:k] ** 2)) < 1.0:
            est[k:k + STEP] = cur
            continue
        y = y - y.mean()
        y = (y / (np.sqrt(y @ y) + 1e-9)).astype(np.float32)
        b = choose(kind, y)
        if halve and b >= 140 and match("plain", b / 2, y) > 0.55 * match("plain", b, y):
            b = b / 2
        cur = b
        est[k:k + STEP] = cur
    tr = json.loads((REPO / f"research/truth/tracks/{tid}.json").read_text(encoding="utf-8"))
    bt = [(b["t"], b["bpm"]) for b in tr["beats"] if b["main"] and b.get("level") in ("M2", "H", "A", "X")
          and b.get("bpm")]
    t = np.array([x[0] for x in bt]); ref = np.array([x[1] for x in bt])
    e = est[np.clip(np.round(t * FPS).astype(int), 0, n - 1)]
    r = e / ref
    return 100 * np.mean(np.abs(r - 1) <= 0.04), 100 * np.mean(np.abs(r - 2) <= 0.08), 100 * np.mean(np.abs(r - 0.5) <= 0.02)


def production(tid):
    z = np.load(REC / f"{tid}.npz")
    est = z["eff"]
    n = len(est)
    tr = json.loads((REPO / f"research/truth/tracks/{tid}.json").read_text(encoding="utf-8"))
    bt = [(b["t"], b["bpm"]) for b in tr["beats"] if b["main"] and b.get("level") in ("M2", "H", "A", "X") and b.get("bpm")]
    t = np.array([x[0] for x in bt]); ref = np.array([x[1] for x in bt])
    r = est[np.clip(np.round(t * FPS).astype(int), 0, n - 1)] / ref
    return 100 * np.mean(np.abs(r - 1) <= 0.04)


def score_fix(tid, kind, tol=0.08, tau_w=16, share=0.5):
    """Production's reported tempo, unless the comb's tempo has not been an octave of production's B over most of
    the last tau_w windows (0.5 s each): then the comb's tempo brought to the octave of production's report."""
    z = np.load(REC / f"{tid}.npz")
    yall, B, eff = z["y"], z["B"], z["eff"]
    n = len(yall)
    est = eff.astype(float).copy()
    D, fix = 0.0, None
    for k in range(M, n, STEP):
        if np.sqrt(np.mean(yall[k - M:k] ** 2)) >= 1.0:
            y = yall[k - M:k] * decay
            y = y - y.mean()
            y = (y / (np.sqrt(y @ y) + 1e-9)).astype(np.float32)
            bp = choose(kind, y)
            r = math.log2(B[k] / bp)
            off = abs(r - round(r)) > tol
            D += ((1.0 if off else 0.0) - D) / tau_w
            fix = bp if (off and D > share) else None
        if fix is not None:
            e = eff[k]
            est[k:k + STEP] = fix if FIX_RAW else fix * 2.0 ** round(math.log2(e / fix))
    tr = json.loads((REPO / f"research/truth/tracks/{tid}.json").read_text(encoding="utf-8"))
    bt = [(b["t"], b["bpm"]) for b in tr["beats"] if b["main"] and b.get("level") in ("M2", "H", "A", "X") and b.get("bpm")]
    t = np.array([x[0] for x in bt]); ref = np.array([x[1] for x in bt])
    r = est[np.clip(np.round(t * FPS).astype(int), 0, n - 1)] / ref
    return 100 * np.mean(np.abs(r - 1) <= 0.04)


def m23_bank(b):
    from research.experiments.models.SubBeatCombAudioAnalyzer import metrical_bank
    return metrical_bank(float(b), FPS, M, 0.5, 0.0).astype(np.float32)


COMBS["m23 half 0.5"] = m23_bank
FIX_RAW = True

if __name__ == "__main__" and sys.argv[1:2] == ["fix"]:
    ids = split["open"]
    print("song:          " + " ".join(f"{t:>5}" for t in ids) + " |  mean")
    print("production     " + " ".join(f"{production(t):5.0f}" for t in ids) + f" | {np.mean([production(t) for t in ids]):5.1f}")
    for kind in ("plain", "m23 half 0.5", "beat profile", "bar profile"):
        right = [score_fix(t, kind) for t in ids]
        print(f"fix {kind[:11]:11s}" + " ".join(f"{x:5.0f}" for x in right) + f" | {np.mean(right):5.1f}", flush=True)
    sys.exit(0)

if __name__ == "__main__":
    kinds = sys.argv[1:] or list(COMBS)
    ids = split["open"]
    print("song:      " + " ".join(f"{t:>5}" for t in ids) + " |  mean")
    print("prod (rec) " + " ".join(f"{production(t):5.0f}" for t in ids) + f" | {np.mean([production(t) for t in ids]):5.1f}")
    for kind in kinds:
        for halve in (False, True):
            rows = [score(t, kind, halve) for t in ids]
            right = [r[0] for r in rows]
            dbl = np.mean([r[1] for r in rows]); hlf = np.mean([r[2] for r in rows])
            print(f"{kind[:14]:14s}{'+M08' if halve else '    '} " + " ".join(f"{x:5.0f}" for x in right)
                  + f" | {np.mean(right):5.1f}  (double {dbl:4.1f}%, half {hlf:4.1f}%)", flush=True)

