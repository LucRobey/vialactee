"""Tuning of `bar_position` on the planned beats (work list M19), on the OPEN tracks only.

Starts from the rule in production (`tune_bar.py`, copied from run 2026-12-04_bar_position, FINAL = music/BarPositionSignal.py)
and adds a second counter that spans 8 of our beats per bar (each position held over two of our beats), for the songs
whose beats run at double speed. Both run side by side on the same evidence; the slot shows the counter whose evidence
fits better over the last beats (forward log-likelihood with forgetting, with a margin).

Inputs as in tune_bar.py: production's `beat` recording (now the planned beats of music/BeatPlanner.py) and the band
capture of run 2026-12-01_kick_false_alarms. The check tracks are never read here.

    PY research/scoreboard/runs/2026-12-04_bar_on_planned_beats/tune_bar8.py sweep
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tune_bar as tb  # noqa: E402
from tune_bar import AHEAD, FINAL, Z, ZV, beat_features, counted, evidence, load, score  # noqa: E402


def replay2(d: dict, P: dict, out_info: dict | None = None) -> np.ndarray:
    """Bar position at each production beat: the 4-state counter and the 8-state one, the better fit shown."""
    pb = d["pb"]
    nb = len(pb)
    if nb < 2:
        return np.zeros(nb)
    gaps = np.diff(pb, prepend=pb[0] - 30)
    ibi = np.array([np.median(gaps[max(1, j - 7):j + 1]) if j > 0 else 30.0 for j in range(nb)])
    ibi = np.clip(ibi, 12, 60)
    f = beat_features(d, pb, ibi)
    if P.get("judge"):
        if "bpm_rec" not in d:
            with np.load(tb.BASE_REC / f"{d['id']}.npz", allow_pickle=True) as z:
                d["bpm_rec"] = np.nan_to_num(z["bpm"].astype(float))
        rep = d["bpm_rec"][np.clip(pb + P.get("judge_shift", 0), 0, len(d["bpm_rec"]) - 1)]
        ratio = rep / (3600.0 / ibi)
        raw = (ratio > P.get("judge_lo", 0.0)) & (ratio < P["judge_r"])
        m = int(P.get("judge_n", 1))
        d["half"] = np.array([raw[max(0, j - m + 1):j + 1].mean() > 0.5 for j in range(len(raw))])
    zs = {k: Z(P["z_tau"]) for k in f if k != "vec"}
    zs["vec"] = ZV(P["z_tau"], 33)
    eps = P["eps"]
    S = {4: np.zeros(4), 8: np.zeros(8)}
    L = {4: 0.0, 8: 0.0}
    lam = 1.0 - 1.0 / P["fit_tau"]
    use8 = False
    pos = np.zeros(nb)
    n8 = 0
    fed = 0
    for j in range(nb):
        while fed < nb and fed <= j:
            for k in f:
                if k != "vec":
                    zs[k].push(f[k][fed])
            zs["vec"].push(np.append(f["vec"][fed], f["chg1"][fed]))
            fed += 1
        r = gaps[j] / ibi[j] if j > 0 else 1.0
        e4 = evidence(f, j, zs, P)
        e8 = np.zeros(8)
        e8[0::2] = e4
        e8[1::2] = P["off"] * e4.mean()
        for n, e in ((4, e4), (8, e8)):
            s = S[n]
            if j > 0:
                step = 0 if r < P["ins_r"] else (2 if r > P["skip_r"] else 1)
                s = np.logaddexp(np.roll(s, step) + np.log(1 - eps), np.log(eps / (n - 1)) + np.logaddexp.reduce(s))
            prior = np.logaddexp.reduce(s) - np.log(n)
            s = s + e
            ll = np.logaddexp.reduce(s) - np.log(n) - prior
            L[n] = lam * L[n] + ll
            s -= s.max()
            s = np.maximum(s, -P["cap"])
            S[n] = s
        if use8:
            use8 = not (L[4] > L[8] + P["margin"])
        else:
            use8 = L[8] > L[4] + P["margin"]
        if P.get("force") is not None:
            use8 = P["force"] == 8
        if P.get("judge"):
            # production's tempo judge reports about half our beat rate: our beats run at double speed
            use8 = bool(d["half"][j])
        n = 8 if use8 else 4
        n8 += use8
        look = np.zeros(n)
        K = int((AHEAD - 2 * ibi[j]) // ibi[j])
        if K > 0 and P["w_ahead"] > 0:
            fr = pb[j] + ibi[j] * np.arange(1, K + 1)
            fk = beat_features(d, np.round(fr).astype(int), np.full(K, ibi[j]))
            for k in range(K):
                e = evidence(fk, k, zs, P)
                if n == 8:
                    ee = np.zeros(8); ee[0::2] = e; ee[1::2] = P["off"] * e.mean()
                    e = ee
                look += P["w_ahead"] * np.roll(e, -(k + 1))
        st = int(np.argmax(S[n] + look))
        pos[j] = st // 2 + 1 if n == 8 else st + 1
    if out_info is not None:
        out_info[d["id"]] = n8 / nb
    return pos


BASE = dict(FINAL, fit_tau=32.0, margin=2.0, off=0.0)


def run(P: dict, data: list, label: str = "") -> float:
    info: dict = {}
    m, per = score(data, lambda d: counted(d, replay2(d, P, info), P["early"]))
    print(f"{label:30s} {100 * m:5.1f} | {per} | share 8: " + " ".join(f"{k}:{100 * v:.0f}" for k, v in info.items()), flush=True)
    return m


def sweep() -> None:
    data = load()
    print(f"{'production rule':30s}", end=" ")
    tb.run(FINAL, data)
    run(BASE, data, "4 and 8 side by side")
    run(dict(BASE, margin=1e9), data, "4 only (sanity)")
    for k, vals in (("margin", (0.5, 4.0, 8.0)), ("fit_tau", (16.0, 64.0, 128.0)), ("off", (-0.5, 0.5))):
        for v in vals:
            run(dict(BASE, **{k: v}), data, f"{k}={v}")


if __name__ == "__main__":
    {"sweep": sweep}[sys.argv[1]]()
