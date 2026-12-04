"""Tuning of the tempo octave decision (work list M08), on the OPEN tracks only (split.json).

capture: play each open track through the production Listener and keep, per tick k (the music at k / 60 s, when it
         arrives): the rise of each of the 32 bands (`dE`), the analyzer's onset stream (`odf_buffer[-1]`), its
         tempo (`bpm`) and its confidence (`confidence_score`).
look:    production's tempo against the truth tempo, and the octave features at production's tempo, track by track.
replay:  an octave rule offline: where the rule says "half", the tempo is halved; graded with grade.tempo_score at
         speaker time (tempo shifted by the 5 s look-ahead), as the scoreboard grades `bpm`. The replay ignores the
         feedback of the tempo on the beat phase: it is a guide, the grade is the measure.

The check tracks are never read here.

    PY research/scoreboard/runs/2026-12-04_octave_backbeat/tune_octave.py capture
    PY research/scoreboard/runs/2026-12-04_octave_backbeat/tune_octave.py look
    PY research/scoreboard/runs/2026-12-04_octave_backbeat/tune_octave.py replay
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))
CAPTURE = REPO / "research" / "scoreboard" / "output" / "tune_octave"
TRACKS = json.loads((REPO / "research" / "analyzer_trials" / "tracks.json").read_text(encoding="utf-8"))
SPLIT = json.loads((REPO / "research" / "scoreboard" / "split.json").read_text(encoding="utf-8"))
OPEN = [t for t in TRACKS["tracks"] if t["id"] in SPLIT["open"]]
FPS = 60.0
LEAD = 300
M = 300


def _capture_one(t: dict) -> str:
    from music.api import Listener
    from tools.choreography_probe import HOP, OfflineClock, load_audio_mono, step_listener
    from tools.listener_config import build_listener_infos

    mono = load_audio_mono(str(REPO / TRACKS["audio_dir"] / t["file"]))
    n = len(mono) // HOP
    with OfflineClock() as clock:
        listener = Listener(build_listener_infos())
        listener.dynamic_audio_latency = 0.0
        a = listener.analyzer
        nb = a.nb_bands
        rise = np.zeros((n, nb), dtype=np.float32)
        odf = np.zeros(n, dtype=np.float32)
        bpm = np.zeros(n, dtype=np.float32)
        conf = np.zeros(n, dtype=np.float32)
        for k in range(n):
            step_listener(listener, mono, k * HOP, clock)
            rise[k] = a.dE[:nb]
            odf[k] = a.odf_buffer[-1]
            bpm[k] = a.bpm
            conf[k] = a.confidence_score
    CAPTURE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CAPTURE / f"{t['id']}.npz", rise=rise, odf=odf, bpm=bpm, conf=conf)
    return f"[{t['id']}] {n} ticks"


def capture() -> None:
    with ProcessPoolExecutor(max_workers=5) as pool:
        for line in pool.map(_capture_one, OPEN):
            print(line, flush=True)


def load() -> list:
    data = []
    for t in OPEN:
        truth = json.loads((REPO / "research" / "truth" / "tracks" / f"{t['id']}.json").read_text(encoding="utf-8"))
        with np.load(CAPTURE / f"{t['id']}.npz") as z:
            cap = {k: z[k] for k in z.files}
        data.append({"id": t["id"], "name": t["file"][:22], "cap": cap, "truth": truth})
    return data


KICK = ((0, 2.0), (1, 1.8), (2, 1.2))
SNARE = ((4, 1.2), (5, 1.2), (14, 0.8), (15, 0.8), (16, 0.8))


def streams(rise: np.ndarray) -> dict:
    k = sum(w * rise[:, b] for b, w in KICK)
    s = sum(w * rise[:, b] for b, w in SNARE)
    hat = 0.30 * rise[:, 22:32].sum(axis=1)
    return {"kick": k, "snare": s, "drum": k + s, "hat": hat}


def alternation(x: np.ndarray, end: int, bpm: float, win: int = M) -> tuple:
    """Over the window of `win` ticks ending at `end`, fold the stream on two beats of `bpm`.

    Returns (r, strong_phase): r = mean energy around the weaker of the two beats of the pair / around the
    stronger one (1 = both beats alike, 0 = every other beat empty), at the best phase of the pair."""
    tau = 60.0 * FPS / bpm
    seg = x[max(0, end - win):end]
    if len(seg) < 2 * tau + 2:
        return 1.0, 0.0
    idx = np.arange(len(seg))
    period = 2.0 * tau
    nbins = max(4, int(round(period)))
    ph = ((idx % period) / period * nbins).astype(int) % nbins
    hist = np.bincount(ph, weights=seg, minlength=nbins) / np.maximum(1, np.bincount(ph, minlength=nbins))
    # energy around each phase: a window of +-3 ticks (the triangular pulse of the templates is about this wide)
    w = 3
    sm = np.array([hist[(np.arange(i - w, i + w + 1)) % nbins].mean() for i in range(nbins)])
    half = nbins // 2
    pair = np.minimum(sm[:half], sm[half:half * 2]) / np.maximum(1e-9, np.maximum(sm[:half], sm[half:half * 2]))
    peak = np.maximum(sm[:half], sm[half:half * 2])
    j = int(np.argmax(peak))           # the beat position of the pair where the stream is strongest
    return float(pair[j]), float(j / nbins)


def backbeat(k: np.ndarray, s: np.ndarray, end: int, bpm: float, beats: float = 2.0, win: int = M) -> tuple:
    """Kick against snare on a cycle of `beats` beats of `bpm`, over the window of `win` ticks ending at `end`.

    Each stream is summarised by its first harmonic on that cycle (a complex number: its angle is where in the
    cycle the stream is loudest, its size how strongly it repeats once per cycle). Returns
    (c, strength): c = cosine of the angle between kick and snare (-1: the snare falls half a cycle after the kick,
    a backbeat; +1: on the same place), strength = geometric mean of the two harmonic sizes, each relative to its
    stream's mean (0: no repetition at that cycle)."""
    lo = max(0, end - win)
    t = np.arange(lo, end, dtype=float)
    period = beats * 60.0 * FPS / bpm
    e = np.exp(-2j * np.pi * t / period)
    ks, ss = k[lo:end], s[lo:end]
    K, S = np.dot(ks, e), np.dot(ss, e)
    mk, ms = ks.sum() + 1e-9, ss.sum() + 1e-9
    c = float(np.real(K * np.conj(S)) / (abs(K) * abs(S) + 1e-12))
    return c, float(np.sqrt(abs(K) / mk * abs(S) / ms))


_TPL: dict = {}


def judge(odf: np.ndarray, end: int, bpm: float) -> float:
    """The production judge's match score (the best Pearson over phases) for one tempo, on the window ending at `end`."""
    from music.comb_kernels import build_dense_phase_bank
    b = int(round(bpm))
    if b not in _TPL:
        _TPL[b] = build_dense_phase_bank(bpm=float(b), fps=FPS, buffer_len=M, pulse_shape="triangular", duty_cycle=0.10)
    m = np.arange(M, dtype=float)
    y = odf[end - M:end] * np.exp(-1.5 * (1.0 - m / (M - 1.0)))
    y = y - y.mean()
    return float(np.max(_TPL[b] @ y) / (np.sqrt(np.sum(y ** 2)) + 1e-6))


def prior(b: float, c: float = 125.0, s: float = 40.0) -> float:
    return 0.5 + 0.5 * np.exp(-0.5 * ((b - c) / s) ** 2)


def look_judge() -> None:
    print("judge score at production's tempo B and at B/2 (median over windows every second, while B is held)")
    for d in load():
        cap, tr = d["cap"], d["truth"]
        beats = [b for b in tr["beats"] if b["main"] and not b["no_beat"]]
        tb = np.median([b["bpm"] for b in beats])
        n = len(cap["bpm"])
        rows = []
        for end in range(M, n, 60):
            b = float(cap["bpm"][end])
            if cap["conf"][end] < 0.3:
                continue
            p1, ph = judge(cap["odf"], end, b), judge(cap["odf"], end, b / 2.0) if b / 2 >= 60 else np.nan
            p2 = judge(cap["odf"], end, b * 2.0) if b * 2 <= 200 else np.nan
            rows.append((b, p1, ph, p2))
        r = np.array(rows)
        print(f"{d['id']} {d['name']:22s} truth {tb:6.1f} prod {np.median(r[:,0]):6.1f}  p(B) {np.nanmedian(r[:,1]):.2f} "
              f"p(B/2) {np.nanmedian(r[:,2]):.2f} ratio {np.nanmedian(r[:,2]/r[:,1]):.2f}  p(2B) {np.nanmedian(r[:,3]):.2f}")


def look() -> None:
    from research.scoreboard import grade
    print("backbeat at production's tempo: c (median), share of windows with c < -0.3, harmonic strength")
    for d in load():
        cap, tr = d["cap"], d["truth"]
        beats = [b for b in tr["beats"] if b["main"] and not b["no_beat"]]
        tb = np.median([b["bpm"] for b in beats])
        st = streams(cap["rise"])
        n = len(cap["bpm"])
        cs = []
        for end in range(M, n, 60):
            b = float(cap["bpm"][end])
            cs.append(backbeat(st["kick"], st["snare"], end, b) + backbeat(st["kick"], st["snare"], end, b / 2.0))
        cs = np.array(cs)
        print(f"{d['id']} {d['name']:22s} truth {tb:6.1f} prod {np.median(cap['bpm']):6.1f}  "
              f"at prod: c {np.median(cs[:,0]):+.2f} back {np.mean(cs[:,0] < -0.3):.2f} str {np.median(cs[:,1]):.2f} | "
              f"at half: c {np.median(cs[:,2]):+.2f} back {np.mean(cs[:,2] < -0.3):.2f} str {np.median(cs[:,3]):.2f}")
    for d in load():
        cap, tr = d["cap"], d["truth"]
        beats = [b for b in tr["beats"] if b["main"] and not b["no_beat"]]
        tb = np.median([b["bpm"] for b in beats])
        st = streams(cap["rise"])
        n = len(cap["bpm"])
        rows = []
        for end in range(M, n, 60):
            b = float(cap["bpm"][end])
            rows.append([b] + [alternation(st[s], end, b)[0] for s in ("kick", "snare", "drum", "hat")] + [alternation(cap["odf"], end, b)[0]])
        rows = np.array(rows)
        ratio = np.median(rows[:, 0]) / tb
        print(f"{d['id']} {d['name']:22s} truth {tb:6.1f} prod {np.median(rows[:,0]):6.1f} (x{ratio:4.2f})  "
              f"alt kick {np.median(rows[:,1]):.2f} snare {np.median(rows[:,2]):.2f} drum {np.median(rows[:,3]):.2f} "
              f"hat {np.median(rows[:,4]):.2f} odf {np.median(rows[:,5]):.2f}")


def est_bpm(cap: dict, rule) -> np.ndarray:
    """Tempo at speaker time under an octave rule evaluated every second on the arrival-time window."""
    st = streams(cap["rise"])
    n = len(cap["bpm"])
    out = cap["bpm"].astype(float).copy()
    decide = np.zeros(n, dtype=bool)
    last = False
    for end in range(M, n):
        if end % 15 == 0:
            last = rule(st, cap, end, float(cap["bpm"][end]))
        decide[end] = last
    out[decide] *= 0.5
    sp = np.full(n, np.nan)
    sp[:n - LEAD] = out[LEAD:]
    return sp


def score(rule, verbose: bool = False) -> float:
    from research.scoreboard import grade
    tot = []
    for d in load():
        tr = d["truth"]
        beats = [b for b in tr["beats"] if b["main"] and not b["no_beat"]]
        ok = np.array([b["level"] in grade.MAY_GRADE for b in beats])
        bt = np.array([b["t"] for b in beats])
        est = est_bpm(d["cap"], rule)
        s = grade.tempo_score(np.nan_to_num(est), FPS, bt[ok], [b["bpm"] for b, k in zip(beats, ok) if k])
        tot.append(s["right"])
        if verbose:
            print(f"  {d['id']} {d['name']:22s} right {s['right']:5.1f} double {s['double']:5.1f} half {s['half']:5.1f}")
    return float(np.mean(tot))


def make_rule(stream: str, thr: float, min_bpm: float):
    def rule(st, cap, end, b):
        if b < min_bpm:
            return False
        r, _ = alternation(st[stream] if stream != "odf" else cap["odf"], end, b)
        return r < thr
    return rule


def judge_rule(thr: float, min_bpm: float):
    """Halve when the tempo is fast and the half tempo matches the onsets nearly as well (p(B/2) / p(B) > thr)."""
    def rule(st, cap, end, b):
        if b < min_bpm or b / 2.0 < 60.0:
            return False
        return judge(cap["odf"], end, b / 2.0) > thr * judge(cap["odf"], end, b)
    return rule


def replay() -> None:
    print("production", round(100 * score(lambda *a: False, verbose=True), 1))
    print("A. alternation of the stream at production's tempo below a threshold, tempo above a floor")
    for stream in ("drum", "odf"):
        for thr in (0.6, 0.7, 0.8):
            print(" ", stream, thr, 140, round(100 * score(make_rule(stream, thr, 140.0)), 1), flush=True)
    print("B. judge ratio p(B/2) / p(B) above a threshold, tempo above a floor")
    for thr in (0.55, 0.6, 0.65, 0.7):
        for mb in (140.0, 155.0):
            print(" ", thr, mb, round(100 * score(judge_rule(thr, mb)), 1), flush=True)
    print("C. halve every tempo above a ceiling (a stronger slow prior)")
    for mb in (140.0, 155.0, 165.0):
        print(" ", mb, round(100 * score(lambda st, cap, end, b, mb=mb: b > mb, verbose=(mb == 155.0)), 1), flush=True)


if __name__ == "__main__":
    {"capture": capture, "look": look, "look_judge": look_judge, "replay": replay}[sys.argv[1]]()
