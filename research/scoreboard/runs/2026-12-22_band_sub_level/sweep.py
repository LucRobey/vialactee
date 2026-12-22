"""Offline replay of band_sub on the open songs: how the level is turned into 0..1.  Usage: PY <this file>"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
from research.scoreboard import grade
from research.scoreboard.scoreboard import TRACKS, TRUTH

BINS = np.arange(2, 6)          # 21.5, 32.3, 43.1, 53.8 Hz

def job(tid):
    from tools.choreography_probe import load_audio_mono
    f = next(t["file"] for t in TRACKS["tracks"] if t["id"] == tid)
    y = load_audio_mono(str(REPO / TRACKS["audio_dir"] / f))
    hop, n = 735, len(y) // 735
    yp = np.concatenate([np.zeros(2048, np.float32), y, np.zeros(4096, np.float32)])
    win = np.hanning(4096)
    k = np.arange(4096)
    basis = np.exp(-2j * np.pi * BINS[:, None] * k / 4096) * win
    scale = 2.0 / (4096 * np.sum(win ** 2))
    ms = np.empty(n)
    for a in range(0, n, 512):
        idx = np.arange(a, min(n, a + 512))[:, None] * hop + k
        ms[a:a + len(idx)] = (np.abs(yp[idx] @ basis.T) ** 2).sum(axis=1) * scale
    db = 10 * np.log10(ms + 1e-12)
    c = np.load(TRUTH / f"{tid}.curves.npz")
    ok = c["loud_db"] > -50
    out = {}
    def g(name, e):
        out[name] = grade.follow_score(e, 60.0, c["sub_db"], 20.0, ok)["corr"]
    g("dB, no limits", db)
    for lo, hi in ((-50, -5), (-60, -10), (-70, -10), (-80, -10), (-60, -15)):
        g(f"fixed scale {lo}..{hi} dB", np.clip((db - lo) / (hi - lo), 0, 1))
    for fall in (0.5, 0.1):
        for rng in (50.0, 60.0):
            ceil, v = -60.0, np.empty(n)
            for i, d in enumerate(db):
                ceil = max(d, ceil - fall / 60.0, -60.0)
                v[i] = min(1.0, max(0.0, 1 + (d - ceil) / rng))
            g(f"ceiling falling {fall} dB/s, range {rng:.0f} dB", v)
    lo60 = np.clip((db + 60) / 50, 0, 1)[::3]
    m = min(len(lo60), len(ok)); s = lo60[:m][ok[:m]]
    return tid, out, [float(np.mean(s <= 0)), float(np.mean(s >= 1)), *[float(x) for x in np.percentile(s, [5, 50, 95])]]

if __name__ == "__main__":
    ids = json.loads((REPO / "research/scoreboard/split.json").read_text(encoding="utf-8"))["open"]
    with ProcessPoolExecutor(5) as p:
        res = list(p.map(job, ids))
    print("correlation with the truth x100, open songs\n" + " " * 38 + " mean  " + "  ".join(t for t, _, _ in res))
    for name in res[0][1]:
        v = [100 * r[1][name] for r in res]
        print(f"{name:38s} {np.mean(v):5.1f}  " + "  ".join(f"{x:.0f}" for x in v))
    print("\nscale -60..-10: share of time at 0, at 1, then value at 5% / 50% / 95% of the time")
    for t, _, s in res:
        print(t, " ".join(f"{x:.2f}" for x in s))
