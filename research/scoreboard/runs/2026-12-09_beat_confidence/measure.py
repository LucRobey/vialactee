"""M27, first step, OPEN tracks only: does a beat confidence built on the measured accent profile tell production's
good beats from its bad ones?

Inputs, all on the song clock (tick k = the music at k / 60 s):
- production's beats: rising edges of the `beat` slot recorded by the scoreboard for the main analyzer
  (output/MultiBandOnsetAudioAnalyzer/<id>.npz, speaker time, recorded after the M20 promotion);
- the onset curve y the tempo comb reads (odf_buffer, per arrival tick), recorded by run 2026-12-09_accent_comb
  (output/accent_comb/<id>.npz); read LAG ticks early, the lag at which that run measured the profile;
- the profile P[0..15] of that run (profile.json, "beat"): the mean onset at 16 positions of a beat, P[0] = 1.

Each production beat outside the truth's no-beat stretches gets a label from the grader's own matching
(grade.match_events, 50 ms, one-to-one): hit (paired with a checked truth beat), false (paired with nothing), or
ignored (paired with an unchecked truth beat). For each beat i, with T the local period (half the distance between the
previous and the next planned beat), the onsets are read at 16 * W positions x_j = t_i + (j - 16 * W0) * T / 16.

Confidences (bigger = more sure):
- peak    : production's own test today, the largest onset within +-100 ms of the beat over the mean onset of the beat;
- corr1/2 : the Pearson correlation of the read onsets with the profile tiled over 1 or 2 beats (2: one beat before);
- margin  : corr2 at the beat minus the best corr2 at any other of the 15 sixteenth shifts (is the beat in the best phase?)
- best_shift : the shift (in sixteenths) with the best corr2 (0 = the beat sits where the profile says).

Separation: AUC = the chance that a random false beat has a lower confidence than a random hit (0.5 = no information).

    PY research/scoreboard/runs/2026-12-09_beat_confidence/measure.py auc      # AUC per confidence, pooled and per song
    PY research/scoreboard/runs/2026-12-09_beat_confidence/measure.py replay   # drop beats under a threshold: F1, found
    PY research/scoreboard/runs/2026-12-09_beat_confidence/measure.py false    # what the false beats are (shift, offset)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO))
from research.scoreboard import grade  # noqa: E402

FPS = 60.0
TOL = 0.05
LAG = -1.0
REC = REPO / "research" / "scoreboard" / "output" / "accent_comb"
BASE_REC = REPO / "research" / "scoreboard" / "output" / "MultiBandOnsetAudioAnalyzer"
PROFILE = np.array(json.loads((HERE.parent / "2026-12-09_accent_comb" / "profile.json").read_text(encoding="utf-8"))["beat"])
SPLIT = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))
TRACKS = {t["id"]: t for t in json.loads((REPO / "research/analyzer_trials/tracks.json").read_text(encoding="utf-8"))["tracks"]}


def load() -> list:
    out = []
    for tid in SPLIT["open"]:
        truth = json.loads((REPO / "research" / "truth" / "tracks" / f"{tid}.json").read_text(encoding="utf-8"))
        beats = [b for b in truth["beats"] if b["main"] and not b["no_beat"]]
        bt = np.array([b["t"] for b in beats])
        ok = np.array([b["level"] in grade.MAY_GRADE for b in beats])
        with np.load(BASE_REC / f"{tid}.npz", allow_pickle=True) as z:
            b = np.nan_to_num(z["beat"].astype(float)) > 0
        n = len(b)
        fr = np.flatnonzero(b & ~np.concatenate(([False], b[:-1])))
        nbm = grade.regions_to_mask([(r["start"], r["end"]) for r in truth["regions"].get("no_beat", [])], n, FPS)
        fr = fr[~nbm[fr]]
        p = fr / FPS
        pair, _ = grade.match_events(p, bt, TOL)
        lab = np.full(len(p), "false", dtype=object)
        for i, j in enumerate(pair):
            if j >= 0:
                lab[j] = "hit" if ok[i] else "ignored"
        near = np.array([np.min(np.abs(bt - t)) if len(bt) else np.nan for t in p])
        with np.load(REC / f"{tid}.npz") as z:
            y = z["y"].astype(float)
        out.append({"id": tid, "name": TRACKS[tid]["file"][:22], "p": p, "lab": lab, "near": near, "y": y,
                    "bt": bt, "ok": ok, "nbr": [(r["start"], r["end"]) for r in truth["regions"].get("no_beat", [])], "n": n})
    return out


def read(y: np.ndarray, times: np.ndarray) -> np.ndarray:
    return np.interp(np.asarray(times) * FPS + LAG, np.arange(len(y)), y)


def periods(p: np.ndarray) -> np.ndarray:
    T = np.empty(len(p))
    for i in range(len(p)):
        a, b = max(0, i - 1), min(len(p) - 1, i + 1)
        T[i] = (p[b] - p[a]) / max(1, b - a)
    return np.clip(T, 0.2, 2.0)


def pearson(a: np.ndarray, b: np.ndarray) -> float:
    a = a - a.mean(); b = b - b.mean()
    d = np.sqrt((a @ a) * (b @ b))
    return float(a @ b / d) if d > 0 else 0.0


def confidences(d: dict) -> dict:
    p, y = d["p"], d["y"]
    T = periods(p)
    m = len(p)
    c = {k: np.zeros(m) for k in ("peak", "corr1", "corr2", "margin", "best_shift")}
    prof1 = PROFILE
    prof2 = np.concatenate([PROFILE, PROFILE])
    for i in range(m):
        t, Ti = p[i], T[i]
        one = read(y, t + np.arange(16) * Ti / 16)
        two = read(y, t - Ti + np.arange(32) * Ti / 16)
        win = read(y, t + np.arange(-6, 7) / FPS)
        c["peak"][i] = win.max() / (one.mean() + 1e-9)
        c["corr1"][i] = pearson(one, prof1)
        c["corr2"][i] = pearson(two, prof2)
        # the same 2-beat window read 48 points wide so it can be shifted by whole sixteenths
        wide = read(y, t - Ti - Ti / 2 + np.arange(64) * Ti / 16)    # starts 8 sixteenths before `two`
        sc = np.array([pearson(wide[8 + s:8 + s + 32], prof2) for s in range(-8, 8)])
        c["margin"][i] = sc[8] - np.max(np.delete(sc, 8))
        c["best_shift"][i] = np.arange(-8, 8)[int(np.argmax(sc))]
    return c


def auc(pos: np.ndarray, neg: np.ndarray) -> float:
    """Chance that a random negative (false beat) scores below a random positive (hit); ties count half."""
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    allv = np.concatenate([neg, pos])
    ranks = allv.argsort().argsort().astype(float) + 1
    # average ranks for ties
    _, inv, cnt = np.unique(allv, return_inverse=True, return_counts=True)
    sums = np.zeros(len(cnt)); np.add.at(sums, inv, ranks)
    ranks = (sums / cnt)[inv]
    rp = ranks[len(neg):].sum()
    return float((rp - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


KEYS = ("peak", "corr1", "corr2", "margin")


def cmd_auc(data: list) -> None:
    pooled = {k: ([], []) for k in KEYS}
    print(f"{'song':26s} {'beats':>5s} {'false':>5s} | " + " ".join(f"{k:>7s}" for k in KEYS))
    for d in data:
        c = confidences(d); d["c"] = c
        h, f = d["lab"] == "hit", d["lab"] == "false"
        row = []
        for k in KEYS:
            pooled[k][0].append(c[k][h]); pooled[k][1].append(c[k][f])
            row.append(auc(c[k][h], c[k][f]))
        print(f"[{d['id']}] {d['name']:21s} {len(d['p']):5d} {int(f.sum()):5d} | " + " ".join(f"{v:7.2f}" for v in row))
    print("pooled (all open songs)        | " + " ".join(f"{auc(np.concatenate(pooled[k][0]), np.concatenate(pooled[k][1])):7.2f}" for k in KEYS))
    print("means hit / false              | " + " ".join(f"{np.mean(np.concatenate(pooled[k][0])):.2f}/{np.mean(np.concatenate(pooled[k][1])):.2f}" for k in KEYS))


def score(d: dict, times: np.ndarray) -> dict:
    n = d["n"]
    fr = np.unique(np.clip(np.round(np.asarray(times) * FPS).astype(int), 0, n - 1))
    hits = fr / FPS
    nb = grade.regions_to_mask(d["nbr"], n, FPS)
    hits = hits[~nb[fr]]
    return grade.event_score(hits, d["bt"], TOL, d["ok"])


def cmd_replay(data: list) -> None:
    for d in data:
        d["c"] = confidences(d)
    def show(label, sel):
        rs = [score(d, d["p"][sel(d)]) for d in data]
        f1 = 100 * np.mean([r["f1"] for r in rs]); fo = 100 * np.mean([r["found"] for r in rs])
        ri = 100 * np.nanmean([r["right"] for r in rs])
        print(f"{label:34s} F1 {f1:5.1f}  found {fo:5.1f}%  right {ri:5.1f}% | " + " ".join(f"{d['id']}:{100 * r['f1']:.0f}" for d, r in zip(data, rs)))
    show("production", lambda d: np.ones(len(d["p"]), bool))
    for k in KEYS:
        allv = np.concatenate([d["c"][k] for d in data])
        for q in (2, 5, 10, 20):
            th = np.percentile(allv, q)
            show(f"drop {k} under p{q} ({th:.2f})", lambda d, k=k, th=th: d["c"][k] >= th)


def cmd_false(data: list) -> None:
    """What the false beats are: their distance to the nearest truth beat (as a share of the period), and the shift the
    profile prefers; and the same for the hits."""
    tot = {"hit": [], "false": []}
    for d in data:
        c = confidences(d)
        T = periods(d["p"])
        for lab in ("hit", "false"):
            s = d["lab"] == lab
            tot[lab].append(np.c_[d["near"][s] / T[s], c["best_shift"][s], np.full(s.sum(), int(d["id"]))])
        f = d["lab"] == "false"
        if f.sum():
            fr = d["near"][f] / T[f]
            print(f"[{d['id']}] {d['name']:21s} false {int(f.sum()):4d}: near truth <0.15 T {np.mean(fr < 0.15) * 100:3.0f}%  "
                  f"0.15-0.35 T {np.mean((fr >= 0.15) & (fr < 0.35)) * 100:3.0f}%  >=0.35 T (off-beat) {np.mean(fr >= 0.35) * 100:3.0f}% | "
                  f"profile prefers shift 0: {np.mean(c['best_shift'][f] == 0) * 100:3.0f}% (hits: {np.mean(c['best_shift'][d['lab'] == 'hit'] == 0) * 100:3.0f}%)")
    for lab in ("hit", "false"):
        a = np.concatenate(tot[lab])
        print(f"{lab:5s}: {len(a)} beats, profile prefers shift 0 on {np.mean(a[:, 1] == 0) * 100:.0f}%, "
              f"shift +-8 (off-beat) on {np.mean(np.abs(a[:, 1]) == 8) * 100:.0f}%, |shift|<=1 on {np.mean(np.abs(a[:, 1]) <= 1) * 100:.0f}%")


if __name__ == "__main__":
    data = load()
    {"auc": cmd_auc, "replay": cmd_replay, "false": cmd_false}[sys.argv[1]](data)
