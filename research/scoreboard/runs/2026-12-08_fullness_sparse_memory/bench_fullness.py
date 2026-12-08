"""Cost and agreement of the sparse fullness memory (work list M12), on the OPEN tracks only.

Feeds the 32 band values recorded from production (run 2026-12-08_bpm_harmonic_rhythm, `tune_rhythm.py capture`,
under research/scoreboard/output/tune_rhythm/) into production's FullnessSignal and into SparseFullnessSignal with
several read intervals, tick by tick at 60 ticks a second, and reports:
  - the time of `update()` per tick (mean over all ticks of the ten tracks, this PC, one process);
  - how far the written value is from production's (mean and largest absolute difference, in octaves of 8);
  - the offline score against the truth's fullness curve (correlation, grade.follow_score).

Since the promotion (2026-12-08) production itself reads the memory every 15 ticks, so "production" below gives the
candidate's numbers; the numbers of FINDINGS.md were made before it.

    PY research/scoreboard/runs/2026-12-08_fullness_sparse_memory/bench_fullness.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
CAPTURE = REPO / "research" / "scoreboard" / "output" / "tune_rhythm"
SPLIT = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))
FPS = 60.0


class _Sig:
    fullness = None


def run(cls, lev: np.ndarray, every: int | None = None) -> tuple:
    from music.AudioIngestion import AudioIngestion
    ing = AudioIngestion({"useMicrophone": False})
    f = cls(ing, 5.0)
    if every is not None:
        f.learn_every = every
    sig = _Sig()
    n = len(lev)
    out = np.full(n, np.nan)
    spent = 0.0
    dt = 1.0 / FPS
    for k in range(n):
        ing.multiband_fft_values[:] = lev[k]
        t0 = time.perf_counter()
        f.update(k * dt, dt, sig)
        spent += time.perf_counter() - t0
        out[k] = np.nan if sig.fullness is None else sig.fullness
    return out, spent / n


def main() -> None:
    from music.FullnessSignal import FullnessSignal
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from candidate_as_graded import SparseFullnessSignal      # the code as graded (since the promotion, the model
                                                              # file is an empty subclass of production)
    from research.scoreboard import grade

    variants = [("production", FullnessSignal, None)] + [(f"every {e}", SparseFullnessSignal, e) for e in (1, 6, 15, 30, 60)]
    res = {name: {"us": [], "diff": [], "maxd": [], "score": []} for name, _, _ in variants}
    for tid in SPLIT["open"]:
        lev = np.load(CAPTURE / f"{tid}.npz")["lev"].astype(np.float64)
        prod = None
        for name, cls, every in variants:
            out, per = run(cls, lev, every)
            if prod is None:
                prod = out
            d = np.abs(np.nan_to_num(out) - np.nan_to_num(prod))
            r = res[name]
            r["us"].append(per * 1e6)
            r["diff"].append(float(d.mean()))
            r["maxd"].append(float(d.max()))
            r["score"].append(_score(grade, out, tid))
        print(f"[{tid}] " + "  ".join(f"{n}: {res[n]['score'][-1]:.1f}" for n, _, _ in variants), flush=True)
    print()
    print("variant        us/tick  mean |diff|  max |diff|  score open")
    for name, _, _ in variants:
        r = res[name]
        print(f"{name:12s}  {np.mean(r['us']):7.1f}  {np.mean(r['diff']):10.4f}  {np.max(r['maxd']):10.4f}  {np.mean(r['score']):9.2f}")


def _score(grade, est: np.ndarray, tid: str) -> float:
    """Correlation with the truth's fullness curve (20 values a second) where the music is not quiet, as the
    fullness run graded it offline. The slot written at tick k describes the music played 5 s (300 ticks) earlier."""
    with np.load(REPO / "research" / "truth" / "tracks" / f"{tid}.curves.npz") as z:
        truth, loud = z["fullness"], z["loud_db"]
    sp = np.nan_to_num(est[300:])
    return 100.0 * grade.follow_score(sp, FPS, truth, 20.0, loud > -50.0)["corr"]


if __name__ == "__main__":
    main()
