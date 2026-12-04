"""Tuning of `bar_position` (work list M09), on the OPEN tracks only (split.json).

Inputs, all on the song clock at 60 ticks a second:
- production's `beat` slot recorded by the scoreboard (research/scoreboard/output/MultiBandOnsetAudioAnalyzer/<id>.npz),
  at speaker time: the beats we would count;
- the capture of run 2026-12-01_kick_false_alarms (research/scoreboard/output/tune_kick_fa/<id>.npz): per tick the
  rise of each of the 32 bands (`rise`, the analyzer's dE) and their level (`level`). These are measured before any
  of the signals promoted since, so they are what the analyzer has today.

Truth: beats[].bar_pos of research/truth/tracks/<id>.json, graded as the scoreboard does
(scoreboard.grade_signal, "beats.bar_pos"): the value at the frame of each main truth beat outside no-beat stretches,
round(t * 60), must equal the truth's number; "checked" counts only the beats whose bar_pos_level may grade (M2).

The check tracks are never read here.

    PY research/scoreboard/runs/2026-12-04_bar_position/tune_bar.py oracle
    PY research/scoreboard/runs/2026-12-04_bar_position/tune_bar.py sweep
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(HERE.parent / "2026-12-01_kick_false_alarms"))
from tune_kick_fa import FPS, load as load_capture  # noqa: E402

TRUTH = REPO / "research" / "truth" / "tracks"
BASE_REC = REPO / "research" / "scoreboard" / "output" / "MultiBandOnsetAudioAnalyzer"
MAY = ("H", "A", "M2", "X")


def load() -> list:
    data = []
    for d in load_capture():
        truth = json.loads((TRUTH / f"{d['id']}.json").read_text(encoding="utf-8"))
        beats = [b for b in truth["beats"] if b["main"] and not b["no_beat"]]
        d["bt"] = np.array([b["t"] for b in beats])
        d["bp"] = np.array([b["bar_pos"] or 0 for b in beats])
        d["ok"] = np.array([(b["bar_pos"] or 0) > 0 and b["bar_pos_level"] in MAY for b in beats])
        d["all_t"] = np.array([b["t"] for b in truth["beats"] if b["main"]])
        with np.load(BASE_REC / f"{d['id']}.npz", allow_pickle=True) as z:
            b = np.nan_to_num(z["beat"].astype(float)) > 0
            d["n_rec"] = len(b)
        d["pb"] = np.flatnonzero(b & ~np.concatenate(([False], b[:-1])))       # production beat frames
        data.append(d)
    return data


def grade(d: dict, est: np.ndarray) -> float:
    """Share of the checked truth beats where est (per frame) equals the truth bar position."""
    n = len(est)
    idx = np.clip(np.round(d["bt"] * FPS).astype(int), 0, n - 1)
    e = est[idx]
    k = d["ok"] & np.isfinite(e)
    return float(np.mean(np.round(e[k]) == d["bp"][k])) if k.any() else np.nan


def score(data: list, est_of) -> tuple:
    vals = [grade(d, est_of(d)) for d in data]
    per = " ".join(f"{d['id']}:{'-' if np.isnan(v) else f'{100 * v:.0f}'}" for d, v in zip(data, vals))
    return float(np.nanmean(vals)), per


def counted(d: dict, pos_of_beat: np.ndarray, early: int = 0) -> np.ndarray:
    """Per-frame value: from `early` ticks before each production beat, that beat's position, held to the next."""
    n = d["n_rec"]
    out = np.full(n, np.nan)
    pb = d["pb"]
    for i, b in enumerate(pb):
        a = max(0, b - early)
        e = n if i + 1 == len(pb) else max(a, pb[i + 1] - early)
        out[a:e] = pos_of_beat[i]
    return out


# ---------------------------------------------------------------- what the beats allow at best

def oracle() -> None:
    data = load()
    print("How production's beats sit against the truth's (open tracks).")
    for d in data:
        pb = d["pb"] / FPS
        # each truth beat: nearest production beat offset
        offs = np.array([min(pb - t, key=abs) for t in d["bt"]]) if len(pb) else np.array([])
        near = np.abs(offs) < 0.07
        ratio = len(pb) / max(1, len(d["all_t"]))
        # best constant phase: position = (i - phi) % 4 + 1 with i the production beat index
        best = []
        for phi in range(4):
            pos = (np.arange(len(pb)) - phi) % 4 + 1
            best.append(grade(d, counted(d, pos, early=3)))
        # best phase per 16-beat block (upper bound of phase tracking on these beats)
        ests = [counted(d, (np.arange(len(pb)) - phi) % 4 + 1, early=3) for phi in range(4)]
        idx = np.clip(np.round(d["bt"] * FPS).astype(int), 0, d["n_rec"] - 1)
        hit = np.array([[np.round(e[idx][j]) == d["bp"][j] if np.isfinite(e[idx][j]) else False for j in range(len(idx))] for e in ests])
        blocks = np.arange(len(idx)) // 16
        good = 0
        for bl in np.unique(blocks):
            m = (blocks == bl) & d["ok"]
            good += hit[:, m].sum(1).max()
        blockwise = good / max(1, d["ok"].sum())
        print(f"[{d['id']}] {d['name']:22s} ours/truth beats {ratio:4.2f}  truth beats with ours within 70 ms {near.mean() * 100:3.0f}%  "
              f"median offset {np.median(offs[near]) * 1000 if near.any() else np.nan:5.0f} ms  "
              f"best fixed phase {100 * max(best):3.0f} (phases {' '.join(f'{100 * b:.0f}' for b in best)})  best phase per 16 beats {100 * blockwise:3.0f}")


# ---------------------------------------------------------------- what marks the first beat of a bar

def db(x: np.ndarray) -> np.ndarray:
    return 10.0 * np.log10(np.maximum(x, 0.0) + 1e-6)


def beat_features(d: dict, frames: np.ndarray, ibi: np.ndarray) -> dict:
    """Features of the beats at `frames` (ticks), each with its beat interval `ibi` (ticks). Each a 1-D array."""
    if "_pre" not in d:
        from scipy.ndimage import maximum_filter1d
        rise = np.maximum(d["cap"]["rise"].astype(float), 0.0)
        lev = np.log(d["cap"]["level"].astype(float) + 1e-4)
        d["_pre"] = dict(
            low=maximum_filter1d(db(rise[:, 0:4].sum(1)), 7), mid=maximum_filter1d(db(rise[:, 8:20].sum(1)), 7),
            high=maximum_filter1d(db(rise[:, 20:32].sum(1)), 7), lowlev=lev[:, 0:4].mean(1),
            cum=np.vstack([np.zeros(lev.shape[1]), np.cumsum(lev, 0)]),
            vec=maximum_filter1d(db(rise), 7, axis=0))
    pre = d["_pre"]
    cum_lev = pre["cum"]
    n = len(pre["low"])
    out = {k: np.zeros(len(frames)) for k in ("low", "mid", "high", "chg1", "chg2", "lowlev")}
    out["vec"] = pre["vec"][np.clip(np.asarray(frames, dtype=int), 0, n - 1)]

    def mean_lev(a: int, b: int, lo: int, hi: int) -> np.ndarray:
        a, b = max(0, min(n, a)), max(0, min(n, b))
        if b <= a:
            return np.zeros(hi - lo)
        return (cum_lev[b, lo:hi] - cum_lev[a, lo:hi]) / (b - a)

    for j, (k, w) in enumerate(zip(frames, ibi)):
        kk = min(max(int(k), 0), n - 1)
        for key in ("low", "mid", "high", "lowlev"):
            out[key][j] = pre[key][kk]
        h = int(w)
        x0, x1 = mean_lev(k - h, k, 4, 26), mean_lev(k, k + h, 4, 26)
        out["chg1"][j] = float(np.linalg.norm((x1 - x1.mean()) - (x0 - x0.mean())))
        x0, x1 = mean_lev(k - 2 * h, k, 4, 26), mean_lev(k, k + 2 * h, 4, 26)
        out["chg2"][j] = float(np.linalg.norm((x1 - x1.mean()) - (x0 - x0.mean())))
    return out


def by_position() -> None:
    """At the truth beats: each feature's mean (z-scored within the song) at bar positions 1..4."""
    data = load()
    keys = ("low", "mid", "high", "chg1", "chg2", "lowlev")
    tot = {k: [] for k in keys}
    for d in data:
        k = d["ok"]
        fr = np.round(d["bt"][k] * FPS).astype(int)
        ibi = np.gradient(d["bt"][k]) * FPS
        ibi = np.clip(ibi, 10, 60)
        f = beat_features(d, fr, ibi)
        pos = d["bp"][k]
        line = []
        for key in keys:
            z = (f[key] - f[key].mean()) / (f[key].std() + 1e-9)
            m = [z[pos == p].mean() for p in (1, 2, 3, 4)]
            tot[key].append(m)
            line.append(f"{key} " + " ".join(f"{v:+.2f}" for v in m))
        print(f"[{d['id']}] " + " | ".join(line))
    print("mean  " + " | ".join(f"{key} " + " ".join(f"{v:+.2f}" for v in np.mean(tot[key], 0)) for key in keys))


# ---------------------------------------------------------------- the live rule, replayed

AHEAD = int(5.0 * FPS)


class Z:
    """Running mean and spread of a value, forgetting with a time constant of tau samples."""

    def __init__(self, tau: float) -> None:
        self.a = 1.0 / tau
        self.m, self.v, self.n = 0.0, 1.0, 0

    def push(self, x: float) -> None:
        self.n += 1
        a = max(self.a, 1.0 / self.n)
        d = x - self.m
        self.m += a * d
        self.v = (1 - a) * (self.v + a * d * d)

    def z(self, x: float) -> float:
        return (x - self.m) / (np.sqrt(self.v) + 1e-6) if self.n > 3 else 0.0


class ZV:
    """Running mean and spread of a vector, per element."""

    def __init__(self, tau: float, dim: int) -> None:
        self.a = 1.0 / tau
        self.m, self.v, self.n = np.zeros(dim), np.ones(dim), 0

    def push(self, x: np.ndarray) -> None:
        self.n += 1
        a = max(self.a, 1.0 / self.n)
        d = x - self.m
        self.m += a * d
        self.v = (1 - a) * (self.v + a * d * d)

    def z(self, x: np.ndarray) -> np.ndarray:
        return (x - self.m) / (np.sqrt(self.v) + 1e-6) if self.n > 3 else np.zeros_like(x)


TEMPLATES: dict = {}


def learn_templates(data: list, leave_out: str | None) -> np.ndarray:
    """Per-position template of the band rises (z-scored within each song) at the truth's checked beats, from every
    open track but `leave_out`. Rows: positions 1..4, minus their mean, so a template only says what differs."""
    acc, cnt = np.zeros((4, 33)), np.zeros(4)
    for d in data:
        if d["id"] == leave_out:
            continue
        k = d["ok"]
        fr = np.round(d["bt"][k] * FPS).astype(int)
        ibi = np.clip(np.gradient(d["bt"][k]) * FPS, 10, 60)
        f = beat_features(d, fr, ibi)
        x = np.hstack([f["vec"], f["chg1"][:, None]])
        z = (x - x.mean(0)) / (x.std(0) + 1e-9)
        for p in range(4):
            m = d["bp"][k] == p + 1
            acc[p] += z[m].sum(0)
            cnt[p] += m.sum()
    T = acc / cnt[:, None]
    return T - T.mean(0)


def evidence(f: dict, j: int, zs: dict, P: dict) -> np.ndarray:
    """Log-evidence of the beat j being at positions 1..4, from its features (z-scored with the running zs)."""
    if P.get("templ") is not None:
        x = np.append(f["vec"][j], f["chg1"][j])
        e = P["w_templ"] * (P["templ"] @ zs["vec"].z(x))
        return np.clip(e, -P["clip"], P["clip"])
    back =P["w_mid"] * zs["mid"].z(f["mid"][j]) + P["w_high"] * zs["high"].z(f["high"][j])
    chg = P["w_chg"] * zs["chg1"].z(f["chg1"][j])
    low = P["w_low"] * zs["low"].z(f["low"][j])
    e = np.array([-back + chg + low, back, -back - chg - low * 0.0, back])
    return np.clip(e, -P["clip"], P["clip"])


def replay(d: dict, P: dict) -> np.ndarray:
    """Bar position at each production beat, as a live tracker would give it."""
    pb = d["pb"]
    nb = len(pb)
    if nb < 2:
        return np.zeros(nb)
    gaps = np.diff(pb, prepend=pb[0] - 30)
    # the beat interval known at each beat: median of the last 8 gaps
    ibi = np.array([np.median(gaps[max(1, j - 7):j + 1]) if j > 0 else 30.0 for j in range(nb)])
    ibi = np.clip(ibi, 12, 60)
    # features of every real beat (for the past) ...
    f = beat_features(d, pb, ibi)
    zs = {k: Z(P["z_tau"]) for k in f if k != "vec"}
    zs["vec"] = ZV(P["z_tau"], 33)
    pos = np.zeros(nb)
    S = np.zeros(4)                      # log score of "this beat is at position p+1"
    eps = P["eps"]
    fed = 0
    for j in range(nb):
        # running statistics fed with the beats heard so far (up to 5 s ahead of the speakers)
        while fed < nb and (pb[fed] <= pb[j] + AHEAD - 2 * ibi[j] if P.get("stats_ahead", True) else fed <= j):
            for k in f:
                if k != "vec":
                    zs[k].push(f[k][fed])
            zs["vec"].push(np.append(f["vec"][fed], f["chg1"][fed]))
            fed += 1
        r = gaps[j] / ibi[j] if j > 0 else 1.0
        if j > 0:
            step = 1
            if r < P["ins_r"]:
                step = 0                       # an inserted beat: the position does not move
            elif r > P["skip_r"]:
                step = 2                       # a beat was missed
            moved = np.roll(S, step)
            S = np.logaddexp(moved + np.log(1 - eps), np.log(eps / 3) + np.logaddexp.reduce(S))
            S -= S.max()
        S = S + evidence(f, j, zs, P)
        S = np.maximum(S, S.max() - P["cap"])
        # look ahead: predicted beats within the 5 s already heard
        look = np.zeros(4)
        K = int((AHEAD - 2 * ibi[j]) // ibi[j])
        if K > 0 and P["w_ahead"] > 0:
            fr = pb[j] + ibi[j] * np.arange(1, K + 1)
            fk = beat_features(d, np.round(fr).astype(int), np.full(K, ibi[j]))
            for k in range(K):
                e = evidence(fk, k, zs, P)
                look += P["w_ahead"] * np.roll(e, -(k + 1))
        pos[j] = int(np.argmax(S + look)) + 1
    return pos


DEFAULT = dict(w_mid=1.0, w_high=0.5, w_chg=0.7, w_low=0.3, clip=3.0, z_tau=64.0, eps=0.05, ins_r=0.7, skip_r=1.6,
               cap=12.0, w_ahead=1.0, early=0)


def run(P: dict, data: list | None = None, show: bool = True) -> float:
    data = data or load()
    m, per = score(data, lambda d: counted(d, replay(d, P), P["early"]))
    if show:
        print(f"{100 * m:5.1f} | {per}")
    return m


def errors(P: dict | None = None) -> None:
    """How far off the wrong positions are: ours minus the truth's, mod 4 (2 = beat 1 taken for beat 3)."""
    P = P or DEFAULT
    data = load()
    tot = np.zeros(4)
    for d in data:
        est = counted(d, replay(d, P), P["early"])
        idx = np.clip(np.round(d["bt"] * FPS).astype(int), 0, len(est) - 1)
        e = est[idx]
        k = d["ok"] & np.isfinite(e)
        diff = (np.round(e[k]).astype(int) - d["bp"][k]) % 4
        c = np.bincount(diff, minlength=4) / max(1, k.sum())
        tot += c
        print(f"[{d['id']}] {d['name']:22s} right {100 * c[0]:3.0f}%  one late {100 * c[1]:3.0f}%  two off {100 * c[2]:3.0f}%  one early {100 * c[3]:3.0f}%")
    tot /= len(data)
    print(f"mean right {100 * tot[0]:.0f}%  +1 {100 * tot[1]:.0f}%  2 off {100 * tot[2]:.0f}%  -1 {100 * tot[3]:.0f}%")


def sweep() -> None:
    data = load()
    base = dict(DEFAULT)
    print("default:", end=" ")
    run(base, data)
    for key, vals in (("w_ahead", (0.0, 0.5, 1.0)), ("eps", (0.01, 0.02, 0.1)), ("w_chg", (0.0, 0.4, 1.0, 1.5)),
                      ("w_high", (0.0, 1.0)), ("w_low", (0.0, 0.6)), ("early", (2, 4)), ("cap", (6.0, 30.0)),
                      ("ins_r", (0.0,)), ("z_tau", (32.0, 128.0))):
        for v in vals:
            P = dict(base, **{key: v})
            print(f"{key}={v}:", end=" ")
            run(P, data)


def templ_loo(P: dict | None = None, truth_beats: bool = False, w_list=(0.1, 0.2, 0.4)) -> None:
    """The learned template, each track scored with a template learned on the nine others."""
    base = dict(P or DEFAULT)
    data = load()
    if truth_beats:
        for d in data:
            d["pb"] = np.round(d["all_t"] * FPS).astype(int)
    T = {d["id"]: learn_templates(data, d["id"]) for d in data}
    for w in w_list:
        vals = []
        for d in data:
            Q = dict(base, templ=T[d["id"]], w_templ=w)
            vals.append(grade(d, counted(d, replay(d, Q), Q["early"])))
        print(f"w_templ {w}: {100 * np.nanmean(vals):5.1f} | " + " ".join(f"{d['id']}:{100 * v:.0f}" for d, v in zip(data, vals)))
    full = learn_templates(data, None)
    print("template on all open tracks (rows: positions 1..4; bands 0..31, then the spectral change):")
    for p in range(4):
        print(f"  {p + 1}: " + " ".join(f"{v:+.2f}" for v in full[p]))


FINAL = dict(DEFAULT, eps=0.01, early=3, w_chg=0.4, w_ahead=0.5, stats_ahead=False)   # the rule of the candidate


def moment(track: str = "13", t0: float = 60.0, n_beats: int = 5) -> None:
    """Every quantity of the final rule on a few beats of one open track."""
    P = FINAL
    data = [d for d in load() if d["id"] == track]
    d = data[0]
    pb = d["pb"]
    gaps = np.diff(pb, prepend=pb[0] - 30)
    ibi = np.clip(np.array([np.median(gaps[max(1, j - 7):j + 1]) if j > 0 else 30.0 for j in range(len(pb))]), 12, 60)
    f = beat_features(d, pb, ibi)
    zs = {k: Z(P["z_tau"]) for k in f if k != "vec"}
    S = np.zeros(4)
    eps = P["eps"]
    pos_all = replay(d, P)
    for j in range(len(pb)):
        for k in zs:
            zs[k].push(f[k][j])
        if j > 0:
            r = gaps[j] / ibi[j]
            step = 0 if r < P["ins_r"] else (2 if r > P["skip_r"] else 1)
            S = np.logaddexp(np.roll(S, step) + np.log(1 - eps), np.log(eps / 3) + np.logaddexp.reduce(S))
            S -= S.max()
        e = evidence(f, j, zs, P)
        S = S + e
        S = np.maximum(S, S.max() - P["cap"])
        if pb[j] / FPS >= t0 and n_beats > 0:
            n_beats -= 1
            tb = d["bt"]
            i = int(np.argmin(np.abs(tb - pb[j] / FPS)))
            print(f"beat at {pb[j] / FPS:7.2f} s (truth beat {tb[i]:.2f} s, truth position {d['bp'][i]})  interval {ibi[j]:.0f} ticks")
            print(f"   z: low {zs['low'].z(f['low'][j]):+.2f}  mid {zs['mid'].z(f['mid'][j]):+.2f}  high {zs['high'].z(f['high'][j]):+.2f}  "
                  f"chg {zs['chg1'].z(f['chg1'][j]):+.2f}   raw: mid {f['mid'][j]:.1f} dB  chg {f['chg1'][j]:.2f}")
            print(f"   evidence e = {' '.join(f'{v:+.2f}' for v in e)}   S after = {' '.join(f'{v:+.2f}' for v in S)}   "
                  f"position given (with look-ahead) {int(pos_all[j])}")


def final_report() -> None:
    data = load()
    print("final rule:", end=" ")
    run(FINAL, data)
    errors(FINAL)


def snare_period() -> None:
    """Correlation of the snare-band rise (z-scored) between our beats 1, 2 and 4 apart, per song."""
    data = load()
    for d in data:
        pb = d["pb"]
        gaps = np.diff(pb, prepend=pb[0] - 30)
        ibi = np.clip(np.array([np.median(gaps[max(1, j - 7):j + 1]) if j > 0 else 30.0 for j in range(len(pb))]), 12, 60)
        f = beat_features(d, pb, ibi)
        out = []
        for key in ("mid", "high"):
            x = f[key] - np.convolve(f[key], np.ones(9) / 9, mode="same")
            z = (x - x.mean()) / (x.std() + 1e-9)
            out.append(f"{key}: " + " ".join(f"lag{L} {np.mean(z[L:] * z[:-L]):+.2f}" for L in (1, 2, 4)))
        print(f"[{d['id']}] {d['name']:22s} ours/truth {len(pb) / len(d['all_t']):.2f}  " + " | ".join(out))


def on_truth_beats(P: dict | None = None) -> None:
    """The same tracker fed with the truth's own beats instead of production's: what the evidence alone can do."""
    P = dict(P or DEFAULT)
    data = load()
    for d in data:
        d["pb"] = np.round(d["all_t"] * FPS).astype(int)
    run(P, data)
    run(dict(P, eps=0.01), data)


def steps() -> None:
    """For each pair of consecutive production beats: how many truth beats lie between them (the true step of the
    count), against the gap measured in our own beat intervals. Also, the parity of the evidence alone."""
    data = load()
    for d in data:
        pb = d["pb"] / FPS
        tb = d["all_t"]
        gaps = np.diff(d["pb"])
        ibi = np.array([np.median(gaps[max(0, j - 8):j]) if j > 0 else gaps[0] for j in range(len(gaps))])
        r = gaps / ibi
        tol = 0.07
        stepn = np.array([np.sum((tb > pb[j] + tol) & (tb <= pb[j + 1] + tol)) for j in range(len(pb) - 1)])
        c = np.bincount(np.minimum(stepn, 3), minlength=4) / len(stepn)
        def rmed(s):
            m = stepn == s
            return f"{np.median(r[m]):.2f}" if m.any() else "-"
        # runs of steps of 1 between slips, in beats
        slips = np.flatnonzero(stepn != 1)
        run_len = np.diff(slips).mean() if len(slips) > 1 else np.nan
        print(f"[{d['id']}] {d['name']:22s} step 0: {100 * c[0]:3.0f}% (gap {rmed(0)})  step 1: {100 * c[1]:3.0f}% (gap {rmed(1)})  "
              f"step 2: {100 * c[2]:3.0f}% (gap {rmed(2)})  3+: {100 * c[3]:3.0f}%   beats between slips {run_len:5.1f}")


if __name__ == "__main__":
    {"oracle": oracle, "pos": by_position, "run": lambda: run(DEFAULT), "sweep": sweep, "errors": errors,
     "steps": steps, "truthbeats": on_truth_beats, "period": snare_period}[sys.argv[1]]()
